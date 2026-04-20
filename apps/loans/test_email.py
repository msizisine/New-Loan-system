"""
Test email functionality for Lesedi Cash loan applications
"""
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings
from apps.loans.email_utils import send_loan_application_email
from apps.loans.models_extended import OnlineLoanApplication


class Command(BaseCommand):
    help = 'Test email functionality for loan applications'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--test-applicant-email',
            type=str,
            help='Test email address for applicant notification'
        )
        parser.add_argument(
            '--test-staff-email',
            type=str,
            help='Test email address for staff notification'
        )
    
    def handle(self, *args, **options):
        self.stdout.write('Testing Lesedi Cash Email Functionality')
        self.stdout.write('=' * 50)
        
        # Test basic email configuration
        self.stdout.write(f'Email Backend: {settings.EMAIL_BACKEND}')
        self.stdout.write(f'Email Host: {settings.EMAIL_HOST}')
        self.stdout.write(f'Email Port: {settings.EMAIL_PORT}')
        self.stdout.write(f'From Email: {settings.DEFAULT_FROM_EMAIL}')
        self.stdout.write(f'Site URL: {settings.SITE_URL}')
        
        # Test basic email sending
        try:
            send_mail(
                subject='Test Email - Lesedi Cash',
                message='This is a test email from Lesedi Cash system.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[options.get('test_applicant_email', 'test@example.com')],
                fail_silently=False
            )
            self.stdout.write(self.style.SUCCESS('Basic email test sent successfully'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Basic email test failed: {str(e)}'))
        
        # Test loan application email with mock data
        try:
            # Create a mock application for testing
            mock_app = OnlineLoanApplication(
                first_name='Test',
                last_name='User',
                emailaddress=options.get('test_applicant_email', 'test@example.com'),
                account_number='LSD12345678',
                required_loan=5000,
                Loan_period=6,
                net_pay=10000,
                id_number='8001015009087'  # Valid SA ID format
            )
            
            send_loan_application_email(mock_app)
            self.stdout.write(self.style.SUCCESS('Loan application email test sent successfully'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Loan application email test failed: {str(e)}'))
        
        self.stdout.write('=' * 50)
        self.stdout.write('Email test completed!')
        
        if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
            self.stdout.write(self.style.WARNING('Note: Using console email backend - emails will appear in console only'))
            self.stdout.write('To send real emails, configure EMAIL_BACKEND to use SMTP')
            self.stdout.write('Set these environment variables:')
            self.stdout.write('- EMAIL_HOST=smtp.gmail.com')
            self.stdout.write('- EMAIL_PORT=587')
            self.stdout.write('- EMAIL_USE_TLS=True')
            self.stdout.write('- EMAIL_HOST_USER=your-email@gmail.com')
            self.stdout.write('- EMAIL_HOST_PASSWORD=your-app-password')
            self.stdout.write('- EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend')
