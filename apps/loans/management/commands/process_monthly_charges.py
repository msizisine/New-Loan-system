"""
Django management command to process monthly charges (interest, service fees, insurance)
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db import transaction
from datetime import date, timedelta
from decimal import Decimal
import logging

from apps.loans.models import Loan
from apps.loans.models_charges import (
    MonthlyCharge, ChargeBatch, ChargeConfiguration
)
from apps.loans.services_charges import ChargeProcessingService

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Process monthly charges (interest, service fees, insurance) for active loans'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--charge-date',
            type=str,
            help='Charge date in YYYY-MM-DD format (default: today)',
        )
        parser.add_argument(
            '--charge-types',
            type=str,
            help='Comma-separated charge types: INTEREST,SERVICE_FEE,INSURANCE (default: all)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Run in dry-run mode (no actual charges applied)',
        )
        parser.add_argument(
            '--loan-id',
            type=int,
            help='Process charges for specific loan only',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force processing even if charges already exist for the date',
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Number of loans to process in each batch (default: 100)',
        )
    
    def handle(self, *args, **options):
        """Main command handler"""
        self.stdout.write("Starting monthly charge processing...")
        
        # Parse arguments
        charge_date = self._parse_charge_date(options.get('charge_date'))
        charge_types = self._parse_charge_types(options.get('charge_types'))
        dry_run = options.get('dry_run', False)
        loan_id = options.get('loan_id')
        force = options.get('force', False)
        batch_size = options.get('batch_size', 100)
        
        self.stdout.write(f"Charge date: {charge_date}")
        self.stdout.write(f"Charge types: {', '.join(charge_types)}")
        self.stdout.write(f"Dry run: {dry_run}")
        self.stdout.write(f"Force: {force}")
        self.stdout.write(f"Batch size: {batch_size}")
        
        if loan_id:
            self.stdout.write(f"Processing single loan: {loan_id}")
        
        try:
            # Initialize charge processing service
            charge_service = ChargeProcessingService()
            
            # Create charge batch
            batch = self._create_charge_batch(charge_date, charge_types)
            
            # Process charges
            results = charge_service.process_monthly_charges(
                charge_date=charge_date,
                charge_types=charge_types,
                batch=batch,
                dry_run=dry_run,
                loan_id=loan_id,
                force=force,
                batch_size=batch_size
            )
            
            # Display results
            self._display_results(results, dry_run)
            
            # Update batch status
            self._update_batch_status(batch, results)
            
            self.stdout.write(self.style.SUCCESS(f"Charge processing completed successfully!"))
            
        except Exception as e:
            logger.error(f"Error processing monthly charges: {str(e)}")
            raise CommandError(f"Charge processing failed: {str(e)}")
    
    def _parse_charge_date(self, charge_date_str):
        """Parse charge date from string"""
        if charge_date_str:
            try:
                return date.fromisoformat(charge_date_str)
            except ValueError:
                raise CommandError(f"Invalid date format: {charge_date_str}. Use YYYY-MM-DD")
        return date.today()
    
    def _parse_charge_types(self, charge_types_str):
        """Parse charge types from string"""
        if charge_types_str:
            types = [t.strip().upper() for t in charge_types_str.split(',')]
            valid_types = [choice[0] for choice in MonthlyCharge.CHARGE_TYPES]
            invalid_types = [t for t in types if t not in valid_types]
            if invalid_types:
                raise CommandError(f"Invalid charge types: {', '.join(invalid_types)}")
            return types
        return [choice[0] for choice in MonthlyCharge.CHARGE_TYPES]
    
    def _create_charge_batch(self, charge_date, charge_types):
        """Create charge batch record"""
        batch = ChargeBatch.objects.create(
            charge_date=charge_date,
            charge_types=','.join(charge_types),
            status='PROCESSING'
        )
        self.stdout.write(f"Created charge batch: {batch.batch_reference}")
        return batch
    
    def _display_results(self, results, dry_run):
        """Display processing results"""
        self.stdout.write("\n" + "="*50)
        self.stdout.write("PROCESSING RESULTS")
        self.stdout.write("="*50)
        
        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - No charges were actually applied"))
        
        self.stdout.write(f"Total loans processed: {results['total_loans']}")
        self.stdout.write(f"Total charges calculated: {results['total_charges']}")
        self.stdout.write(f"Charges applied: {results['applied_charges']}")
        self.stdout.write(f"Charges failed: {results['failed_charges']}")
        self.stdout.write(f"Charges waived: {results['waived_charges']}")
        
        self.stdout.write(f"\nAmount Summary:")
        self.stdout.write(f"Total amount calculated: R{results['total_amount']:.2f}")
        self.stdout.write(f"Amount applied: R{results['applied_amount']:.2f}")
        self.stdout.write(f"Amount failed: R{results['failed_amount']:.2f}")
        
        if results['errors']:
            self.stdout.write(f"\nErrors encountered: {len(results['errors'])}")
            for error in results['errors'][:5]:  # Show first 5 errors
                self.stdout.write(self.style.ERROR(f"  - {error}"))
            if len(results['errors']) > 5:
                self.stdout.write(f"  ... and {len(results['errors']) - 5} more errors")
        
        if results['warnings']:
            self.stdout.write(f"\nWarnings: {len(results['warnings'])}")
            for warning in results['warnings'][:5]:  # Show first 5 warnings
                self.stdout.write(self.style.WARNING(f"  - {warning}"))
            if len(results['warnings']) > 5:
                self.stdout.write(f"  ... and {len(results['warnings']) - 5} more warnings")
    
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
            'dry_run': results.get('dry_run', False)
        }
        batch.error_details = {
            'errors': results['errors'][:10],  # Store first 10 errors
            'warnings': results['warnings'][:10]  # Store first 10 warnings
        }
        batch.save()
        
        self.stdout.write(f"Batch {batch.batch_reference} updated with status: {batch.status}")


class ChargeProcessingService:
    """Service for processing monthly charges"""
    
    def process_monthly_charges(self, charge_date, charge_types, batch, dry_run=False, 
                                loan_id=None, force=False, batch_size=100):
        """Process monthly charges for active loans"""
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
            'dry_run': dry_run,
            'processing_time': 0
        }
        
        start_time = timezone.now()
        
        try:
            # Get loans to process
            loans = self._get_loans_to_process(charge_date, charge_types, loan_id, force)
            results['total_loans'] = loans.count()
            
            if results['total_loans'] == 0:
                results['warnings'].append("No loans found to process")
                return results
            
            # Process loans in batches
            for i in range(0, results['total_loans'], batch_size):
                batch_loans = loans[i:i + batch_size]
                
                for loan in batch_loans:
                    try:
                        loan_results = self._process_loan_charges(
                            loan, charge_date, charge_types, dry_run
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
            
        except Exception as e:
            results['errors'].append(f"Processing failed: {str(e)}")
        
        finally:
            results['processing_time'] = (timezone.now() - start_time).total_seconds()
        
        return results
    
    def _get_loans_to_process(self, charge_date, charge_types, loan_id=None, force=False):
        """Get loans that need charge processing"""
        queryset = Loan.objects.filter(
            status__in=['ACTIVE', 'ARREARS']
        ).select_related('customer', 'loan_product')
        
        if loan_id:
            queryset = queryset.filter(id=loan_id)
        
        if not force:
            # Exclude loans that already have charges for this date and type
            existing_charges = MonthlyCharge.objects.filter(
                charge_date=charge_date,
                charge_type__in=charge_types,
                status__in=['PENDING', 'APPLIED']
            ).values_list('loan_id', 'charge_type')
            
            # Create exclusion list
            exclude_loans = set()
            for loan_id, charge_type in existing_charges:
                exclude_loans.add(loan_id)
            
            if exclude_loans:
                queryset = queryset.exclude(id__in=exclude_loans)
                logger.info(f"Excluded {len(exclude_loans)} loans with existing charges")
        
        return queryset
    
    def _process_loan_charges(self, loan, charge_date, charge_types, dry_run):
        """Process charges for a single loan"""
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
                charge = self._calculate_charge(loan, charge_type, charge_date)
                
                if charge is None:
                    results['warnings'].append(f"Loan {loan.id}: No {charge_type} charge calculated")
                    continue
                
                results['total_charges'] += 1
                results['total_amount'] += charge.charge_amount
                
                if dry_run:
                    results['applied_charges'] += 1
                    results['applied_amount'] += charge.charge_amount
                    results['warnings'].append(f"DRY RUN: Would apply {charge_type} R{charge.charge_amount} to loan {loan.id}")
                    continue
                
                # Apply the charge
                charge.apply_charge()
                results['applied_charges'] += 1
                results['applied_amount'] += charge.charge_amount
                
            except Exception as e:
                results['failed_charges'] += 1
                results['failed_amount'] += Decimal('0')  # Would be calculated if charge was created
                results['errors'].append(f"Loan {loan.id} {charge_type}: {str(e)}")
        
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
