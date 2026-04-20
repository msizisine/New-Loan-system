"""
Test configuration for notification services
This file contains test credentials and settings for development/testing purposes.
"""
import os
import sys
import django
from django.conf import settings
from django.core.management import execute_from_command_line
from apps.loans.models import OnlineLoanApplication
from apps.loans.notifications import (send_quotation_email, send_quotation_whatsapp, send_agreement_notification, send_agreement_whatsapp)
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

def setup_django():
    """Setup Django environment for testing"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
    django.setup()

def create_test_application():
    """Create a test loan application for testing notifications"""
    from apps.customers.models import Customer
    
    # Create or get test customer
    customer, created = Customer.objects.get_or_create(
        id_number='9001011234567',
        defaults={
            'title': 'Mr',
            'first_name': 'Test',
            'last_name': 'User',
            'cellphone_number': '+27831111111',
            'emailaddress': 'test.user@example.com',
            'address_street': '123 Test Street',
            'address_town': 'Johannesburg',
            'address_postcode': '2000',
        }
    )
    
    # Create test loan application
    application = OnlineLoanApplication.objects.create(
        customer=customer,
        required_loan=5000.00,
        Loan_period=6,
        employment_status='Employed',
        monthly_income=15000.00,
        employer_name='Test Company',
        employer_contact='Test Contact',
        purpose='Personal Loan',
        created_at=datetime.now()
    )
    
    print(f"✅ Created test application #{application.id}")
    return application

def test_email_notifications():
    """Test email notification functionality"""
    print("\n📧 Testing Email Notifications...")
    
    try:
        # Create test application
        application = create_test_application()
        
        # Test quotation email
        print(f"📧 Sending quotation email to {application.emailaddress}...")
        quotation_data = {
            'monthly_installment': 833.33,
            'valid_until': (datetime.now() + timedelta(days=30)).strftime("%B %d, %Y")
        }
        
        success = send_quotation_email(application, quotation_data)
        if success:
            print("✅ Quotation email sent successfully!")
        else:
            print("❌ Failed to send quotation email")
        
        # Test agreement acceptance email
        print(f"\n📧 Sending agreement acceptance email for {application.emailaddress}...")
        success = send_agreement_notification(application, 'electronic signature')
        if success:
            print("✅ Agreement acceptance email sent successfully!")
        else:
            print("❌ Failed to send agreement acceptance email")
            
        print("📧 Check your email inbox for test messages")
        print("📧 Email configuration:")
        print(f"   Server: {settings.EMAIL_HOST}")
        print(f"   Port: {settings.EMAIL_PORT}")
        print(f"   Username: {settings.EMAIL_HOST_USER}")
        print(f"   TLS: {settings.EMAIL_USE_TLS}")
        
    except Exception as e:
        print(f"❌ Email test failed: {str(e)}")

def test_whatsapp_notifications():
    """Test WhatsApp notification functionality"""
    print("\n📱 Testing WhatsApp Notifications...")
    
    try:
        # Check if WhatsApp is enabled
        if not settings.TWILIO_WHATSAPP_ENABLED:
            print("⚠️ WhatsApp is not enabled in settings")
            return
        
        print(f"📧 WhatsApp configuration:")
        print(f"   Account SID: {settings.TWILIO_ACCOUNT_SID[:10]}...")
        print(f"   From Number: {settings.TWILIO_BUSINESS_WHATSAPP_NUMBER}")
        print(f"   Enabled: {settings.TWILIO_WHATSAPP_ENABLED}")
        
        # Create test application
        application = create_test_application()
        
        # Test quotation WhatsApp
        print(f"\n📱 Sending quotation WhatsApp to {application.cellphone_number}...")
        quotation_data = {
            'monthly_installment': 833.33,
            'valid_until': (datetime.now() + timedelta(days=30)).strftime("%B %d, %Y")
        }
        
        success = send_quotation_whatsapp(application, quotation_data)
        if success:
            print("✅ Quotation WhatsApp sent successfully!")
        else:
            print("❌ Failed to send quotation WhatsApp")
        
        # Test agreement acceptance WhatsApp
        print(f"\n📱 Sending agreement acceptance WhatsApp to {application.cellphone_number}...")
        success = send_agreement_whatsapp(application, 'electronic signature')
        if success:
            print("✅ Agreement acceptance WhatsApp sent successfully!")
        else:
            print("❌ Failed to send agreement acceptance WhatsApp")
            
        print("\n📱 Check your WhatsApp for test messages")
        print("📱 Test recipients:")
        for recipient in settings.TWILIO_BUSINESS_WHATSAPP_NUMBER:
            print(f"   {recipient}")
        
    except Exception as e:
        print(f"❌ WhatsApp test failed: {str(e)}")

def test_notification_integration():
    """Test complete notification system integration"""
    print("\n🔄 Testing Complete Notification System...")
    
    try:
        # Create test application
        application = create_test_application()
        
        # Test 1: Send quotation
        print("\n📋 Test 1: Sending quotation...")
        quotation_data = {
            'monthly_installment': 833.33,
            'valid_until': (datetime.now() + timedelta(days=30)).strftime("%B %d, %Y")
        }
        
        # Send email
        email_success = send_quotation_email(application, quotation_data)
        print(f"   Email result: {'✅ Success' if email_success else '❌ Failed'}")
        
        # Send WhatsApp
        whatsapp_success = send_quotation_whatsapp(application, quotation_data)
        print(f"   WhatsApp result: {'✅ Success' if whatsapp_success else '❌ Failed'}")
        
        # Test 2: Accept agreement
        print("\n📋 Test 2: Accepting agreement...")
        agreement_success = send_agreement_notification(application, 'electronic signature')
        print(f"   Agreement notification result: {'✅ Success' if agreement_success else '❌ Failed'}")
        
        # Summary
        print("\n📊 Test Summary:")
        print(f"   Application ID: #{application.id}")
        print(f"   Borrower Email: {application.emailaddress}")
        print(f"   Borrower Phone: {application.cellphone_number}")
        print(f"   Email Notifications: {'✅ Working' if email_success else '❌ Failed'}")
        print(f"   WhatsApp Notifications: {'✅ Working' if whatsapp_success else '❌ Failed'}")
        print(f"   Agreement Notifications: {'✅ Working' if agreement_success else '❌ Failed'}")
        
        if email_success and whatsapp_success and agreement_success:
            print("\n🎉 All notification systems are working correctly!")
        else:
            print("\n⚠️ Some notification systems need attention")
            
    except Exception as e:
        print(f"❌ Integration test failed: {str(e)}")

def main():
    """Main test function"""
    print("🚀 Lesedi Cash Notification System Test")
    print("=" * 50)
    
    # Setup Django
    setup_django()
    
    # Run tests
    test_email_notifications()
    test_whatsapp_notifications()
    test_notification_integration()
    
    print("\n" + "=" * 50)
    print("✅ Testing completed!")
    print("\n📋 Next Steps:")
    print("1. Check email inbox for test messages")
    print("2. Check WhatsApp for test messages")
    print("3. Verify all notification functions work in production")
    print("4. Update settings with real credentials for production")

if __name__ == '__main__':
    main()

# Test Email Configuration
TEST_EMAIL_SETTINGS = {
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,
    'smtp_username': 'lesedicash.test@gmail.com',
    'smtp_password': 'your-test-app-password',  # Use app-specific password
    'from_email': 'Lesedi Cash <noreply@lesedicash.co.za>',
    'use_tls': True,
}

# Test SMS Configuration (Clickatell)
TEST_SMS_SETTINGS = {
    'api_url': 'https://api.clickatell.com/http/sendmsg',
    'api_key': 'your-clickatell-api-key',
    'from_number': '+27831111111',
    'test_recipients': [
        '+27831111111',  # Test number 1
        '+27832222222',  # Test number 2
    ],
}

# Test WhatsApp Configuration (Twilio)
TEST_WHATSAPP_SETTINGS = {
    'account_sid': 'your-twilio-sid',
    'auth_token': 'your-twilio-token',
    'from_number': 'whatsapp:+14155238886',
    'test_recipients': [
        '+27831111111',  # Test number 1
        '+27832222222',  # Test number 2
    ],
}

# Test Recipients
TEST_RECIPIENTS = {
    'email': [
        'test.user1@example.com',
        'test.user2@example.com',
    ],
    'sms': [
        '+27831111111',
        '+27832222222',
    ],
    'whatsapp': [
        '+27831111111',
        '+27832222222',
    ],
}

# Development Mode Flags
DEVELOPMENT_MODE = True  # Set to False in production

# Instructions for Setup
"""
To set up notification testing:

1. EMAIL SETUP:
   - Create a Gmail account: lesedicash.test@gmail.com
   - Enable 2-factor authentication
   - Generate app-specific password (not regular password)
   - Update settings.py with these credentials

2. SMS SETUP (Clickatell):
   - Sign up at https://www.clickatell.com
   - Get API key from dashboard
   - Add test phone numbers to your account
   - Update NOTIFICATION_SETTINGS['sms']['api_key']

3. WHATSAPP SETUP (Twilio):
   - Sign up at https://www.twilio.com
   - Get Account SID and Auth Token
   - Purchase WhatsApp-enabled number
   - Update NOTIFICATION_SETTINGS['whatsapp']

4. TESTING:
   - Run: python manage.py test_notifications
   - Check logs for delivery status
   - Verify test messages are received

5. PRODUCTION:
   - Set DEVELOPMENT_MODE = False
   - Use real credentials in environment variables
   - Never commit real credentials to version control
"""
