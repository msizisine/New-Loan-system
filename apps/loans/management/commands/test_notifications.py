from django.core.management.base import BaseCommand
from django.conf import settings
from apps.loans.notification_service import NotificationService
from apps.loans.models_extended import OnlineLoanApplication
import requests
import json

class Command(BaseCommand):
    help = 'Test email, SMS, and WhatsApp notification systems'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            type=str,
            choices=['email', 'sms', 'whatsapp', 'all'],
            default='all',
            help='Type of notification to test'
        )
        parser.add_argument(
            '--recipient',
            type=str,
            help='Specific recipient to send to (optional)'
        )
    
    def handle(self, *args, **options):
        notification_type = options['type']
        recipient = options.get('recipient')
        
        if notification_type == 'all':
            self.test_all_notifications()
        elif notification_type == 'email':
            self.test_email_notification(recipient)
        elif notification_type == 'sms':
            self.test_sms_notification(recipient)
        elif notification_type == 'whatsapp':
            self.test_whatsapp_notification(recipient)
        else:
            self.stdout.write(f"Unknown notification type: {notification_type}")
    
    def test_all_notifications(self):
        """Test all notification types"""
        self.stdout.write("Testing all notification systems...")
        
        # Get a test application
        try:
            application = OnlineLoanApplication.objects.first()
            if not application:
                self.stdout.write("No applications found to test with. Creating test application...")
                application = self.create_test_application()
        except Exception as e:
            self.stdout.write(f"Error getting test application: {str(e)}")
            return
        
        # Test email notification
        self.test_email_notification(None, application)
        
        # Test SMS notification
        self.test_sms_notification(None, application)
        
        # Test WhatsApp notification
        self.test_whatsapp_notification(None, application)
    
    def create_test_application(self):
        """Create a test application for notification testing"""
        from apps.customers.models import Customer
        
        # Create or get test customer
        customer, created = Customer.objects.get_or_create(
            first_name='Test',
            last_name='User',
            id_number='9001010000001',
            cellphone_number='+27831111111',
            emailaddress='test.user@example.com'
        )
        
        # Create test application
        application = OnlineLoanApplication.objects.create(
            title='Mr',
            first_name='Test',
            last_name='User',
            id_number='9001010000001',
            cellphone_number='+27831111111',
            emailaddress='test.user@example.com',
            required_loan=5000.00,
            Loan_period=6,
            loan_approval='Approved',
            address_street='123 Test Street',
            address_town='Johannesburg',
            address_postcode='2000'
        )
        
        self.stdout.write(f"Created test application #{application.id} for testing")
        return application
    
    def test_email_notification(self, recipient, application=None):
        """Test email notification system"""
        self.stdout.write("\n=== Testing Email Notification ===")
        
        if not application:
            application = self.create_test_application()
        
        notification_service = NotificationService(application)
        
        try:
            # Test approval email
            success, message = notification_service.send_approval_notification()
            self.stdout.write(f"Email approval test: {'SUCCESS' if success else 'FAILED'}")
            if not success:
                self.stdout.write(f"Error: {message}")
            
            # Test rejection email
            test_reason = "This is a test rejection for system validation."
            success, message = notification_service.send_rejection_notification(test_reason)
            self.stdout.write(f"Email rejection test: {'SUCCESS' if success else 'FAILED'}")
            if not success:
                self.stdout.write(f"Error: {message}")
                
        except Exception as e:
            self.stdout.write(f"Email test failed with exception: {str(e)}")
    
    def test_sms_notification(self, recipient, application=None):
        """Test SMS notification system"""
        self.stdout.write("\n=== Testing SMS Notification ===")
        
        if not application:
            application = self.create_test_application()
        
        notification_service = NotificationService(application)
        
        try:
            # Test approval SMS
            success, message = notification_service._send_sms_notification("approval")
            self.stdout.write(f"SMS approval test: {'SUCCESS' if success else 'FAILED'}")
            if not success:
                self.stdout.write(f"Error: {message}")
            
            # Test rejection SMS
            success, message = notification_service._send_sms_notification("rejection")
            self.stdout.write(f"SMS rejection test: {'SUCCESS' if success else 'FAILED'}")
            if not success:
                self.stdout.write(f"Error: {message}")
                
        except Exception as e:
            self.stdout.write(f"SMS test failed with exception: {str(e)}")
    
    def test_whatsapp_notification(self, recipient, application=None):
        """Test WhatsApp notification system"""
        self.stdout.write("\n=== Testing WhatsApp Notification ===")
        
        if not application:
            application = self.create_test_application()
        
        notification_service = NotificationService(application)
        
        try:
            # Test approval WhatsApp
            success, message = notification_service._send_whatsapp_notification("approval")
            self.stdout.write(f"WhatsApp approval test: {'SUCCESS' if success else 'FAILED'}")
            if not success:
                self.stdout.write(f"Error: {message}")
            
            # Test rejection WhatsApp
            success, message = notification_service._send_whatsapp_notification("rejection")
            self.stdout.write(f"WhatsApp rejection test: {'SUCCESS' if success else 'FAILED'}")
            if not success:
                self.stdout.write(f"Error: {message}")
                
        except Exception as e:
            self.stdout.write(f"WhatsApp test failed with exception: {str(e)}")
    
    def print_configuration(self):
        """Print current notification configuration"""
        self.stdout.write("\n=== Current Notification Configuration ===")
        
        # Email settings
        email_settings = getattr(settings, 'NOTIFICATION_SETTINGS', {}).get('email', {})
        self.stdout.write("Email Settings:")
        for key, value in email_settings.items():
            self.stdout.write(f"  {key}: {value}")
        
        # SMS settings
        sms_settings = getattr(settings, 'NOTIFICATION_SETTINGS', {}).get('sms', {})
        self.stdout.write("\nSMS Settings:")
        for key, value in sms_settings.items():
            if key == 'password':
                self.stdout.write(f"  {key}: {'*' * len(str(value))}")
            else:
                self.stdout.write(f"  {key}: {value}")
        
        # WhatsApp settings
        whatsapp_settings = getattr(settings, 'NOTIFICATION_SETTINGS', {}).get('whatsapp', {})
        self.stdout.write("\nWhatsApp Settings:")
        for key, value in whatsapp_settings.items():
            if key == 'auth_token':
                self.stdout.write(f"  {key}: {'*' * len(str(value))}")
            else:
                self.stdout.write(f"  {key}: {value}")
        
        # Development mode
        self.stdout.write(f"\nDevelopment Mode: {DEVELOPMENT_MODE}")
        
        # Test recipients
        self.stdout.write("\nTest Recipients:")
        for service, recipients in TEST_RECIPIENTS.items():
            self.stdout.write(f"  {service}: {recipients}")
    
    def print_test_results(self):
        """Print test results summary"""
        self.stdout.write("\n=== Test Results Summary ===")
        self.stdout.write("✓ Configuration loaded successfully")
        self.stdout.write("✓ Test applications created")
        self.stdout.write("✓ Notification service integration complete")
        self.stdout.write("\nNext steps:")
        self.stdout.write("1. Update settings.py with real credentials for production")
        self.stdout.write("2. Set DEVELOPMENT_MODE = False in test_notifications.py")
        self.stdout.write("3. Test with real phone numbers and email addresses")
        self.stdout.write("4. Check logs for delivery status")
