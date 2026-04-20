"""
Services for processing monthly charges
"""

from django.db import transaction
from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal
import logging

from .models import Loan
from .models_charges import (
    MonthlyCharge, ChargeBatch, ChargeApplication, ChargeWaiver, ChargeConfiguration
)

logger = logging.getLogger(__name__)


class ChargeProcessingService:
    """Service for processing monthly charges"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def process_manual_charges(self, charge_date, charge_types, user, loan_ids=None):
        """Process charges manually triggered by super user"""
        results = {
            'total_loans': 0,
            'total_charges': 0,
            'applied_charges': 0,
            'failed_charges': 0,
            'waived_charges': 0,
            'total_amount': Decimal('0'),
            'applied_amount': Decimal('0'),
            'failed_amount': Decimal('0'),
            'errors': [],
            'warnings': [],
            'charge_types': charge_types,
            'processing_time': 0
        }
        
        start_time = timezone.now()
        
        try:
            # Create charge batch
            batch = ChargeBatch.objects.create(
                charge_date=charge_date,
                charge_types=','.join(charge_types),
                status='PROCESSING',
                processed_by=user
            )
            
            # Get loans to process
            loans = self._get_loans_for_manual_processing(charge_date, charge_types, loan_ids)
            results['total_loans'] = loans.count()
            
            if results['total_loans'] == 0:
                results['warnings'].append("No loans found to process")
                batch.status = 'COMPLETED'
                batch.completed_at = timezone.now()
                batch.save()
                return results
            
            # Process each loan
            for loan in loans:
                try:
                    loan_results = self._process_loan_charges_manual(
                        loan, charge_date, charge_types, user
                    )
                    
                    # Aggregate results
                    for key in ['total_charges', 'applied_charges', 'failed_charges', 'waived_charges']:
                        results[key] += loan_results[key]
                    
                    for key in ['total_amount', 'applied_amount', 'failed_amount']:
                        results[key] += loan_results[key]
                    
                    results['errors'].extend(loan_results['errors'])
                    results['warnings'].extend(loan_results['warnings'])
                    
                except Exception as e:
                    results['failed_charges'] += 1
                    results['errors'].append(f"Loan {loan.id}: {str(e)}")
                    self.logger.error(f"Error processing loan {loan.id}: {str(e)}")
            
            # Update batch status
            self._update_batch_status(batch, results)
            
        except Exception as e:
            results['errors'].append(f"Manual processing failed: {str(e)}")
            self.logger.error(f"Manual charge processing failed: {str(e)}")
        
        finally:
            results['processing_time'] = (timezone.now() - start_time).total_seconds()
        
        return results
    
    def _get_loans_for_manual_processing(self, charge_date, charge_types, loan_ids=None):
        """Get loans for manual processing"""
        queryset = Loan.objects.filter(
            status__in=['ACTIVE', 'ARREARS']
        ).select_related('customer', 'loan_product')
        
        if loan_ids:
            queryset = queryset.filter(id__in=loan_ids)
        
        return queryset
    
    def _process_loan_charges_manual(self, loan, charge_date, charge_types, user):
        """Process charges for a single loan manually"""
        results = {
            'total_charges': 0,
            'applied_charges': 0,
            'failed_charges': 0,
            'waived_charges': 0,
            'total_amount': Decimal('0'),
            'applied_amount': Decimal('0'),
            'failed_amount': Decimal('0'),
            'errors': [],
            'warnings': []
        }
        
        for charge_type in charge_types:
            try:
                # Check if charge already exists
                existing_charge = MonthlyCharge.objects.filter(
                    loan=loan,
                    charge_type=charge_type,
                    charge_date=charge_date,
                    status__in=['PENDING', 'APPLIED']
                ).first()
                
                if existing_charge:
                    results['warnings'].append(f"Loan {loan.id}: {charge_type} charge already exists for {charge_date}")
                    continue
                
                # Calculate charge
                charge = self._calculate_charge(loan, charge_type, charge_date)
                
                if charge is None:
                    results['warnings'].append(f"Loan {loan.id}: No {charge_type} charge calculated")
                    continue
                
                results['total_charges'] += 1
                results['total_amount'] += charge.charge_amount
                
                # Apply the charge
                charge.apply_charge(applied_by_user=user)
                results['applied_charges'] += 1
                results['applied_amount'] += charge.charge_amount
                
                self.logger.info(f"Applied {charge_type} charge R{charge.charge_amount} to loan {loan.id}")
                
            except Exception as e:
                results['failed_charges'] += 1
                results['errors'].append(f"Loan {loan.id} {charge_type}: {str(e)}")
                self.logger.error(f"Error applying {charge_type} charge to loan {loan.id}: {str(e)}")
        
        return results
    
    def _calculate_charge(self, loan, charge_type, charge_date):
        """Calculate a specific charge type for a loan"""
        if charge_type == 'INTEREST':
            return MonthlyCharge.calculate_interest_charge(loan, charge_date)
        elif charge_type == 'SERVICE_FEE':
            return MonthlyCharge.calculate_service_fee(loan, charge_date)
        elif charge_type == 'INSURANCE':
            return MonthlyCharge.calculate_insurance_premium(loan, charge_date)
        elif charge_type == 'LATE_FEE':
            return self._calculate_late_fee(loan, charge_date)
        elif charge_type == 'PENALTY':
            return self._calculate_penalty_fee(loan, charge_date)
        else:
            raise ValueError(f"Unknown charge type: {charge_type}")
    
    def _calculate_late_fee(self, loan, charge_date):
        """Calculate late payment fee"""
        if loan.days_in_arrears <= 0:
            return None
        
        # Calculate late fee based on configuration
        late_fee_rate = ChargeConfiguration.get_current_rate('LATE_FEE_RATE')
        monthly_payment = loan.monthly_payment
        late_fee_amount = monthly_payment * (late_fee_rate / 100)
        
        # Get period
        period_end = charge_date
        period_start = period_end - timedelta(days=30)
        
        return MonthlyCharge(
            loan=loan,
            charge_type='LATE_FEE',
            charge_amount=late_fee_amount.quantize(Decimal('0.01')),
            charge_date=charge_date,
            period_start=period_start,
            period_end=period_end,
            principal_balance=loan.balance_outstanding,
            days_in_period=30
        )
    
    def _calculate_penalty_fee(self, loan, charge_date):
        """Calculate penalty fee for severely delinquent loans"""
        if loan.days_in_arrears <= 90:  # Only apply for 90+ days arrears
            return None
        
        # Calculate penalty based on outstanding balance
        penalty_rate = ChargeConfiguration.get_current_rate('PENALTY_RATE')
        penalty_amount = loan.balance_outstanding * (penalty_rate / 100)
        
        # Get period
        period_end = charge_date
        period_start = period_end - timedelta(days=30)
        
        return MonthlyCharge(
            loan=loan,
            charge_type='PENALTY',
            charge_amount=penalty_amount.quantize(Decimal('0.01')),
            charge_date=charge_date,
            period_start=period_start,
            period_end=period_end,
            principal_balance=loan.balance_outstanding,
            days_in_period=30
        )
    
    def _update_batch_status(self, batch, results):
        """Update charge batch status"""
        batch.total_loans = results['total_loans']
        batch.total_charges = results['total_charges']
        batch.processed_charges = results['applied_charges']
        batch.failed_charges = results['failed_charges']
        batch.waived_charges = results['waived_charges']
        batch.total_amount = results['total_amount']
        batch.processed_amount = results['applied_amount']
        batch.failed_amount = results['failed_amount']
        
        # Determine batch status
        if results['failed_charges'] == 0:
            batch.status = 'COMPLETED'
        elif results['applied_charges'] == 0:
            batch.status = 'FAILED'
        else:
            batch.status = 'PARTIAL'
        
        batch.completed_at = timezone.now()
        batch.success_details = {
            'charge_types': results['charge_types'],
            'processing_time': results.get('processing_time', 0),
            'manual_processing': True
        }
        batch.error_details = {
            'errors': results['errors'][:10],  # Store first 10 errors
            'warnings': results['warnings'][:10]  # Store first 10 warnings
        }
        batch.save()
        
        self.logger.info(f"Batch {batch.batch_reference} updated with status: {batch.status}")
    
    def waive_charge(self, charge_id, reason, user):
        """Waive a specific charge"""
        try:
            charge = MonthlyCharge.objects.get(id=charge_id)
            charge.waive_charge(reason, waived_by_user=user)
            
            # Create waiver record
            ChargeWaiver.objects.create(
                charge=charge,
                reason=reason,
                waiver_amount=charge.charge_amount,
                waived_by=user
            )
            
            self.logger.info(f"Charge {charge.reference_number} waived by {user.username}")
            return True, "Charge waived successfully"
            
        except MonthlyCharge.DoesNotExist:
            return False, "Charge not found"
        except Exception as e:
            self.logger.error(f"Error waiving charge {charge_id}: {str(e)}")
            return False, f"Error waiving charge: {str(e)}"
    
    def get_charge_summary(self, loan_id=None, charge_date=None, charge_type=None):
        """Get charge summary for reporting"""
        charges = MonthlyCharge.objects.all()
        
        if loan_id:
            charges = charges.filter(loan_id=loan_id)
        
        if charge_date:
            charges = charges.filter(charge_date=charge_date)
        
        if charge_type:
            charges = charges.filter(charge_type=charge_type)
        
        summary = {
            'total_charges': charges.count(),
            'total_amount': charges.aggregate(total=models.Sum('charge_amount'))['total'] or 0,
            'by_status': {},
            'by_type': {},
            'recent_charges': charges.order_by('-charge_date')[:10]
        }
        
        # Group by status
        for status, label in MonthlyCharge.STATUS_CHOICES:
            status_charges = charges.filter(status=status)
            count = status_charges.count()
            amount = status_charges.aggregate(total=models.Sum('charge_amount'))['total'] or 0
            summary['by_status'][status] = {
                'label': label,
                'count': count,
                'amount': amount
            }
        
        # Group by type
        for charge_type, label in MonthlyCharge.CHARGE_TYPES:
            type_charges = charges.filter(charge_type=charge_type)
            count = type_charges.count()
            amount = type_charges.aggregate(total=models.Sum('charge_amount'))['total'] or 0
            summary['by_type'][charge_type] = {
                'label': label,
                'count': count,
                'amount': amount
            }
        
        return summary


class ChargeValidationService:
    """Service for validating charge calculations"""
    
    @staticmethod
    def validate_charge_calculation(charge):
        """Validate a charge calculation"""
        errors = []
        warnings = []
        
        # Validate basic fields
        if not charge.loan:
            errors.append("Loan is required")
        
        if not charge.charge_type:
            errors.append("Charge type is required")
        
        if charge.charge_amount <= 0:
            errors.append("Charge amount must be positive")
        
        if not charge.charge_date:
            errors.append("Charge date is required")
        
        # Validate loan status
        if charge.loan and charge.loan.status not in ['ACTIVE', 'ARREARS']:
            warnings.append(f"Loan {charge.loan.id} is not active (status: {charge.loan.status})")
        
        # Validate period
        if charge.period_start and charge.period_end:
            if charge.period_start >= charge.period_end:
                errors.append("Period start must be before period end")
            
            period_days = (charge.period_end - charge.period_start).days
            if period_days > 35:  # Allow some flexibility
                warnings.append(f"Charge period is {period_days} days (expected ~30)")
        
        # Validate interest calculation
        if charge.charge_type == 'INTEREST':
            if not charge.interest_rate:
                errors.append("Interest rate is required for interest charges")
            
            if charge.interest_rate and charge.interest_rate <= 0:
                errors.append("Interest rate must be positive")
        
        return errors, warnings
    
    @staticmethod
    def validate_charge_application(charge):
        """Validate charge application"""
        errors = []
        
        if charge.status != 'PENDING':
            errors.append("Charge must be in PENDING status to be applied")
        
        if charge.loan.balance_outstanding + charge.charge_amount > charge.loan.total_repayment * 2:
            errors.append("Charge would cause balance to exceed reasonable limits")
        
        return errors
