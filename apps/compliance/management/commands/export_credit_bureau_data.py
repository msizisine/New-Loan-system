"""
Django management command to export credit bureau data (Regulations 70 & 71)
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.http import HttpResponse
import csv
from datetime import date, timedelta
import logging

from apps.loans.models import Loan, LoanApplication
from apps.customers.models import Customer
from apps.payments.models import Payment

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Export credit bureau data (Regulations 70 & 71) in required format'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--month',
            type=int,
            help='Month number (1-12)',
        )
        parser.add_argument(
            '--year',
            type=int,
            help='Year (defaults to current year)',
        )
        parser.add_argument(
            '--output',
            type=str,
            help='Output file path (if not specified, prints to stdout)',
        )
        parser.add_argument(
            '--format',
            type=str,
            choices=['csv', 'json'],
            default='csv',
            help='Output format (default: csv)',
        )
    
    def handle(self, *args, **options):
        """Main command handler"""
        self.stdout.write("Starting credit bureau data export...")
        
        # Parse arguments
        month = options.get('month')
        year = options.get('year', timezone.now().year)
        output_file = options.get('output')
        output_format = options.get('format', 'csv')
        
        # Determine month if not provided
        if not month:
            current_month = timezone.now().month
            month = current_month
            self.stdout.write(f"Auto-detected month: {month}")
        
        # Calculate month dates
        period_start = date(year, month, 1)
        if month == 12:
            period_end = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            period_end = date(year, month + 1, 1) - timedelta(days=1)
        
        self.stdout.write(f"Period: {period_start} to {period_end}")
        self.stdout.write(f"Output format: {output_format}")
        
        try:
            # Generate credit bureau data
            credit_data = self._generate_credit_bureau_data(period_start, period_end)
            
            if output_format == 'csv':
                output = self._generate_csv(credit_data)
            else:
                output = self._generate_json(credit_data)
            
            if output_file:
                with open(output_file, 'w', newline='', encoding='utf-8') as f:
                    f.write(output)
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Credit bureau data exported to {output_file}"
                    )
                )
            else:
                self.stdout.write("\n" + "="*50)
                self.stdout.write("CREDIT BUREAU DATA EXPORT:")
                self.stdout.write("="*50)
                self.stdout.write(output)
                self.stdout.write("="*50)
            
        except Exception as e:
            logger.error(f"Error exporting credit bureau data: {str(e)}")
            raise CommandError(f"Credit bureau data export failed: {str(e)}")
    
    def _generate_credit_bureau_data(self, period_start, period_end):
        """Generate credit bureau data for the period"""
        from apps.loans.models import Loan
        from apps.customers.models import Customer
        from apps.payments.models import Payment
        
        credit_data = []
        
        # Get all active loans
        active_loans = Loan.objects.filter(
            status__in=['ACTIVE', 'ARREARS']
        ).select_related('customer', 'loan_application')
        
        for loan in active_loans:
            customer = loan.customer
            if not customer:
                continue
            
            # Get payment history for the period
            payments = Payment.objects.filter(
                loan=loan,
                payment_date__date__gte=period_start,
                payment_date__date__lte=period_end
            )
            
            # Calculate current status
            account_status = 'CURRENT' if loan.status == 'ACTIVE' else 'IN_ARREARS'
            days_past_due = loan.days_in_arrears if loan.status == 'ARREARS' else 0
            
            # Credit bureau record (Regulation 70 format)
            record = {
                # Consumer Information
                'id_number': customer.south_african_id or '',
                'first_name': customer.first_name or '',
                'last_name': customer.last_name or '',
                'date_of_birth': customer.date_of_birth.strftime('%Y%m%d') if customer.date_of_birth else '',
                
                # Account Information
                'account_number': loan.account_number or str(loan.id),
                'account_type': 'MICRO_LOAN',  # or other loan types
                'account_open_date': loan.disbursement_date.strftime('%Y%m%d') if loan.disbursement_date else '',
                'account_status': account_status,
                
                # Balance Information
                'current_balance': str(loan.balance_outstanding),
                'original_amount': str(loan.principal_amount),
                'monthly_payment': str(loan.monthly_payment),
                
                # Payment Information
                'days_past_due': days_past_due,
                'payment_amount_due': str(loan.monthly_payment),
                'payment_amount_actual': str(sum(p.amount for p in payments if p.amount)),
                'payment_date': payments.last().payment_date.strftime('%Y%m%d') if payments.exists() else '',
                
                # Interest Rate
                'interest_rate': str(loan.interest_rate),
                
                # Lender Information
                'lender_code': 'LESDI001',  # Should be configured
                'lender_name': 'Lesedi Cash',
                
                # Reporting Period
                'reporting_date': period_end.strftime('%Y%m%d'),
                'reporting_month': period_end.strftime('%Y%m'),
                
                # Additional Information (Regulation 71)
                'term_months': loan.term_months,
                'installment_number': self._get_current_installment(loan),
                'total_installments': loan.term_months,
            }
            
            credit_data.append(record)
        
        return credit_data
    
    def _get_current_installment(self, loan):
        """Calculate current installment number"""
        if not loan.disbursement_date:
            return 0
        
        days_since_disbursement = (timezone.now().date() - loan.disbursement_date).days
        current_installment = (days_since_disbursement // 30) + 1
        return min(current_installment, loan.term_months)
    
    def _generate_csv(self, credit_data):
        """Generate CSV format output"""
        if not credit_data:
            return "No credit data to export"
        
        # CSV headers based on NCR Regulation 70/71 requirements
        fieldnames = [
            'id_number', 'first_name', 'last_name', 'date_of_birth',
            'account_number', 'account_type', 'account_open_date', 'account_status',
            'current_balance', 'original_amount', 'monthly_payment',
            'days_past_due', 'payment_amount_due', 'payment_amount_actual', 'payment_date',
            'interest_rate', 'lender_code', 'lender_name',
            'reporting_date', 'reporting_month',
            'term_months', 'installment_number', 'total_installments'
        ]
        
        output = []
        # Add header
        output.append(','.join(fieldnames))
        
        # Add data rows
        for record in credit_data:
            row = []
            for field in fieldnames:
                value = str(record.get(field, '')).replace(',', ';')  # Escape commas
                row.append(value)
            output.append(','.join(row))
        
        return '\n'.join(output)
    
    def _generate_json(self, credit_data):
        """Generate JSON format output"""
        import json
        return json.dumps(credit_data, indent=2, default=str)
