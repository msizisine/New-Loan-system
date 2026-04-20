"""
Django management command to generate NCR Form 39 (Statistical Returns)
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db import transaction
from datetime import date, timedelta
from decimal import Decimal
import logging

from apps.compliance.models import ComplianceReport, NCRRegistration
from apps.loans.models import Loan, LoanApplication
from apps.customers.models import Customer
from apps.payments.models import Payment

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Generate NCR Form 39 (Statistical Returns) for a specific quarter'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--quarter',
            type=int,
            choices=[1, 2, 3, 4],
            help='Quarter number (1-4)',
        )
        parser.add_argument(
            '--year',
            type=int,
            help='Year (defaults to current year)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Run in dry-run mode (no report created)',
        )
    
    def handle(self, *args, **options):
        """Main command handler"""
        self.stdout.write("Starting NCR Form 39 generation...")
        
        # Parse arguments
        quarter = options.get('quarter')
        year = options.get('year', timezone.now().year)
        dry_run = options.get('dry_run', False)
        
        # Determine quarter if not provided
        if not quarter:
            current_month = timezone.now().month
            quarter = (current_month - 1) // 3 + 1
            self.stdout.write(f"Auto-detected quarter: {quarter}")
        
        # Calculate quarter dates
        quarter_dates = self._get_quarter_dates(quarter, year)
        period_start = quarter_dates['start']
        period_end = quarter_dates['end']
        
        self.stdout.write(f"Period: {period_start} to {period_end}")
        self.stdout.write(f"Dry run: {dry_run}")
        
        try:
            # Get active NCR registration
            ncr_registration = NCRRegistration.objects.filter(is_active=True).first()
            if not ncr_registration:
                raise CommandError('No active NCR registration found. Please configure NCR registration details.')
            
            # Check if report already exists for this period
            existing_report = ComplianceReport.objects.filter(
                report_type='NCR_FORM_39',
                period_start=period_start,
                period_end=period_end
            ).first()
            
            if existing_report:
                self.stdout.write(
                    self.style.WARNING(
                        f"NCR Form 39 already exists for Q{quarter} {year}. "
                        f"Report ID: {existing_report.id}"
                    )
                )
                return
            
            # Generate report data
            report_data = self._generate_report_data(period_start, period_end)
            
            if dry_run:
                self.stdout.write("\n" + "="*50)
                self.stdout.write("DRY RUN - Report Data:")
                self.stdout.write("="*50)
                for key, value in report_data.items():
                    self.stdout.write(f"{key}: {value}")
                self.stdout.write("="*50)
                return
            
            # Create compliance report
            with transaction.atomic():
                report = ComplianceReport.objects.create(
                    report_type='NCR_FORM_39',
                    period_start=period_start,
                    period_end=period_end,
                    ncr_registration=ncr_registration,
                    **report_data
                )
                report.calculate_deadline()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"NCR Form 39 generated successfully! "
                    f"Report ID: {report.id}, "
                    f"Submission Deadline: {report.submission_deadline}"
                )
            )
            
        except Exception as e:
            logger.error(f"Error generating NCR Form 39: {str(e)}")
            raise CommandError(f"NCR Form 39 generation failed: {str(e)}")
    
    def _get_quarter_dates(self, quarter, year):
        """Calculate start and end dates for a quarter"""
        quarter_start = {
            1: date(year, 1, 1),
            2: date(year, 4, 1),
            3: date(year, 7, 1),
            4: date(year, 10, 1),
        }
        
        quarter_end = {
            1: date(year, 3, 31),
            2: date(year, 6, 30),
            3: date(year, 9, 30),
            4: date(year, 12, 31),
        }
        
        return {
            'start': quarter_start[quarter],
            'end': quarter_end[quarter]
        }
    
    def _generate_report_data(self, period_start, period_end):
        """Generate NCR Form 39 report data"""
        from apps.loans.models import Loan, LoanApplication
        from apps.customers.models import Customer
        from apps.payments.models import Payment
        
        data = {}
        
        # Credit Agreement Statistics (Section 2)
        applications = LoanApplication.objects.filter(
            created_at__date__gte=period_start,
            created_at__date__lte=period_end
        )
        
        data['total_applications'] = applications.count()
        data['approved_loans'] = applications.filter(status='APPROVED').count()
        data['rejected_loans'] = applications.filter(status='REJECTED').count()
        
        # Calculate disbursed amount
        loans_disbursed = Loan.objects.filter(
            disbursement_date__date__gte=period_start,
            disbursement_date__date__lte=period_end
        )
        data['total_disbursed'] = sum(
            loan.amount_disbursed for loan in loans_disbursed if loan.amount_disbursed
        )
        data['new_agreements_period'] = data['approved_loans']
        
        # Calculate terminated agreements
        loans_terminated = Loan.objects.filter(
            termination_date__date__gte=period_start,
            termination_date__date__lte=period_end
        )
        data['terminated_agreements'] = loans_terminated.count()
        
        # Portfolio Statistics (Section 3)
        active_loans = Loan.objects.filter(status='ACTIVE')
        data['active_loans'] = active_loans.count()
        data['total_portfolio_value'] = sum(
            loan.amount_disbursed for loan in active_loans if loan.amount_disbursed
        )
        
        loans_in_arrears = Loan.objects.filter(status='ARREARS')
        data['loans_in_arrears'] = loans_in_arrears.count()
        
        written_off = Loan.objects.filter(status='WRITTEN_OFF')
        data['written_off_loans'] = written_off.count()
        
        if data['active_loans'] > 0:
            data['arrears_percentage'] = (data['loans_in_arrears'] / data['active_loans']) * 100
        
        # Arrears by Aging Buckets (Section 4)
        today = timezone.now().date()
        arrears_30 = 0
        arrears_60 = 0
        arrears_90 = 0
        arrears_over_90 = 0
        
        for loan in loans_in_arrears:
            if loan.last_payment_date:
                days_in_arrears = (today - loan.last_payment_date).days
                if days_in_arrears <= 30:
                    arrears_30 += 1
                elif days_in_arrears <= 60:
                    arrears_60 += 1
                elif days_in_arrears <= 90:
                    arrears_90 += 1
                else:
                    arrears_over_90 += 1
        
        data['arrears_0_30_days'] = arrears_30
        data['arrears_31_60_days'] = arrears_60
        data['arrears_61_90_days'] = arrears_90
        data['arrears_over_90_days'] = arrears_over_90
        
        # Interest Rate Compliance (Section 5)
        max_rate = Decimal('32.5')  # NCR maximum for micro-loans
        all_loans = Loan.objects.filter(status__in=['ACTIVE', 'ARREARS'])
        interest_rates = [loan.interest_rate for loan in all_loans if loan.interest_rate]
        
        if interest_rates:
            data['average_interest_rate'] = sum(interest_rates) / len(interest_rates)
            data['maximum_interest_rate'] = max(interest_rates)
            
            # Check for violations
            violating_loans = [loan for loan in all_loans if loan.interest_rate and loan.interest_rate > max_rate]
            data['interest_rate_violations'] = len(violating_loans)
            data['interest_violations_amount'] = sum(
                (loan.interest_rate - max_rate) * loan.amount_disbursed / 100
                for loan in violating_loans
                if loan.amount_disbursed
            )
        
        # FICA Compliance (Section 6)
        customers = Customer.objects.all()
        fica_verified = customers.filter(fica_verified=True).count()
        fica_pending = customers.filter(fica_verified=False).count()
        data['fica_verified_customers'] = fica_verified
        data['fica_pending_customers'] = fica_pending
        
        if customers.count() > 0:
            data['fica_compliance_rate'] = (fica_verified / customers.count()) * 100
        
        # Calculate total repayments
        repayments = Payment.objects.filter(
            payment_date__date__gte=period_start,
            payment_date__date__lte=period_end,
            status='COMPLETED'
        )
        data['total_repayments'] = sum(payment.amount for payment in repayments if payment.amount)
        
        # Default values for manual fields
        data['total_complaints'] = 0
        data['complaints_resolved'] = 0
        data['complaints_outstanding'] = 0
        data['complaints_within_timeline'] = 0
        data['staff_trained_count'] = 0
        data['total_staff_count'] = 0
        data['training_hours_completed'] = 0
        data['risk_assessment_conducted'] = False
        data['risk_mitigation_strategies'] = ''
        
        return data
