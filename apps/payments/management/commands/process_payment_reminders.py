"""
Django management command to process payment reminders
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from datetime import date, timedelta
import logging

from apps.payments.services_reminders import PaymentReminderService

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Process payment reminders (generate, send, and retry)'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--action',
            type=str,
            choices=['generate', 'send', 'retry', 'all'],
            default='all',
            help='Action to perform: generate, send, retry, or all'
        )
        
        parser.add_argument(
            '--target-date',
            type=str,
            help='Target date for reminder generation (YYYY-MM-DD format)'
        )
        
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Run in dry-run mode (no actual sending)'
        )
        
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output'
        )
        
        parser.add_argument(
            '--loan-id',
            type=int,
            help='Process specific loan only'
        )
    
    def handle(self, *args, **options):
        self.verbose = options['verbose']
        self.dry_run = options['dry_run']
        
        if self.verbose:
            self.stdout.write(self.style.SUCCESS('Starting payment reminder processing...'))
        
        # Parse target date
        target_date = None
        if options['target_date']:
            try:
                target_date = date.fromisoformat(options['target_date'])
            except ValueError:
                self.stdout.write(self.style.ERROR('Invalid target date format. Use YYYY-MM-DD'))
                return
        
        # Initialize service
        service = PaymentReminderService()
        
        # Process based on action
        if options['action'] in ['generate', 'all']:
            self.generate_reminders(service, target_date, options['loan_id'])
        
        if options['action'] in ['send', 'all']:
            self.send_reminders(service)
        
        if options['action'] in ['retry', 'all']:
            self.retry_failed_reminders(service)
        
        if self.verbose:
            self.stdout.write(self.style.SUCCESS('Payment reminder processing completed'))
    
    def generate_reminders(self, service, target_date, loan_id=None):
        """Generate payment reminders"""
        try:
            if self.verbose:
                self.stdout.write(f'Generating reminders for date: {target_date or "today"}')
            
            if loan_id:
                # Generate reminders for specific loan
                from apps.loans.models import Loan
                from apps.payments.models import PaymentSchedule
                
                try:
                    loan = Loan.objects.get(id=loan_id)
                    payment_schedule = PaymentSchedule.objects.filter(
                        loan=loan,
                        is_paid=False
                    ).order_by('installment_number').first()
                    
                    if payment_schedule:
                        reminders = service._generate_loan_reminders(
                            loan, payment_schedule, target_date or timezone.now().date()
                        )
                        self.stdout.write(
                            self.style.SUCCESS(f'Generated {len(reminders)} reminders for loan {loan_id}')
                        )
                    else:
                        self.stdout.write(f'No payment schedule found for loan {loan_id}')
                
                except Loan.DoesNotExist:
                    self.stdout.write(self.style.ERROR(f'Loan {loan_id} not found'))
            else:
                # Generate reminders for all loans
                count = service.generate_reminders(target_date)
                self.stdout.write(
                    self.style.SUCCESS(f'Generated {count} reminders total')
                )
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error generating reminders: {str(e)}'))
    
    def send_reminders(self, service):
        """Send pending reminders"""
        try:
            if self.verbose:
                self.stdout.write('Sending pending reminders...')
            
            if self.dry_run:
                # Count pending reminders without sending
                from apps.payments.models_reminders import PaymentReminder
                
                pending_count = PaymentReminder.objects.filter(
                    status='PENDING',
                    scheduled_date__lte=timezone.now()
                ).count()
                
                self.stdout.write(
                    self.style.WARNING(f'DRY RUN: Would send {pending_count} pending reminders')
                )
            else:
                # Actually send reminders
                result = service.send_pending_reminders()
                self.stdout.write(
                    self.style.SUCCESS(f'Sent {result["sent"]} reminders, {result["failed"]} failed')
                )
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error sending reminders: {str(e)}'))
    
    def retry_failed_reminders(self, service):
        """Retry failed reminders"""
        try:
            if self.verbose:
                self.stdout.write('Retrying failed reminders...')
            
            if self.dry_run:
                # Count retryable reminders without retrying
                from apps.payments.models_reminders import PaymentReminder
                from django.db.models import F
                
                retryable_count = PaymentReminder.objects.filter(
                    status='FAILED'
                ).filter(
                    retry_count__lt=F('max_retries')
                ).count()
                
                self.stdout.write(
                    self.style.WARNING(f'DRY RUN: Would retry {retryable_count} failed reminders')
                )
            else:
                # Actually retry reminders
                count = service.retry_failed_reminders()
                self.stdout.write(
                    self.style.SUCCESS(f'Retried {count} failed reminders')
                )
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error retrying reminders: {str(e)}'))
