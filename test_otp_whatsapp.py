#!/usr/bin/env python
"""
Test WhatsApp OTP functionality
"""

import os
import sys
import django

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.notification_service import NotificationService
from apps.loans.models_extended import OnlineLoanApplication
from django.conf import settings

def test_otp_whatsapp():
    """Test WhatsApp OTP sending functionality"""
    print("WhatsApp OTP Test")
    print("=" * 50)
    
    # Check notification settings
    notification_settings = getattr(settings, 'NOTIFICATION_SETTINGS', {})
    whatsapp_settings = notification_settings.get('whatsapp', {})
    
    print("WhatsApp Settings:")
    for key, value in whatsapp_settings.items():
        print(f"  {key}: {value}")
    
    print(f"\nWhatsApp Enabled: {whatsapp_settings.get('enabled', False)}")
    print(f"Account SID: {whatsapp_settings.get('account_sid', 'NOT SET')}")
    print(f"Auth Token: {'SET' if whatsapp_settings.get('auth_token') else 'NOT SET'}")
    print(f"From Number: {whatsapp_settings.get('from_number', 'NOT SET')}")
    
    # Get an application to test with
    try:
        from apps.loans.models_extended import OnlineLoanApplication
        applications = OnlineLoanApplication.objects.all()
        if not applications.exists():
            print("\nNo online loan applications found. Creating test application...")
            
            # Create test application if needed
            app = OnlineLoanApplication.objects.create(
                title='Mr',
                first_name='Test',
                last_name='User',
                cellphone_number='+27831111111',
                emailaddress='test@example.com',
                required_loan=15000,
                Loan_period=12,
                loan_approval='Approved'
            )
            print(f"Created test application: {app.id}")
            application = app
        else:
            application = applications.first()
            print(f"Using existing application: {application.id}")
    except Exception as e:
        print(f"Error accessing OnlineLoanApplication: {str(e)}")
        # Create a mock application for testing
        class MockApplication:
            def __init__(self):
                self.id = 1
                self.cellphone_number = '+27831111111'
                self.emailaddress = 'test@example.com'
                self.first_name = 'Test'
                self.last_name = 'User'
        
        application = MockApplication()
        print("Using mock application for testing")
    
    # Test WhatsApp notification directly
    print(f"\nTesting WhatsApp OTP for application {application.id}...")
    
    notification_service = NotificationService(application)
    
    # Simulate OTP message
    otp = "123456"
    message = f"Your OTP for loan agreement acceptance is: {otp}. This code will expire in 10 minutes."
    
    # Check if we're in test mode
    account_sid = whatsapp_settings.get('account_sid')
    auth_token = whatsapp_settings.get('auth_token')
    enabled = whatsapp_settings.get('enabled', False)
    
    if not enabled or not account_sid or account_sid == '' or not auth_token or auth_token == '' or 'AC1234567890' in account_sid:
        print(f"\n[TEST MODE DETECTED]")
        print(f"WhatsApp enabled: {enabled}")
        print(f"Account SID: {account_sid}")
        print(f"Using test credentials - no real WhatsApp API call")
        
        # Simulate test WhatsApp message
        recipient = application.cellphone_number
        print(f"\n[TEST MODE] WhatsApp to {recipient}: {message}")
        print(f"[TEST MODE] No real WhatsApp API call due to test credentials")
        print(f"[TEST MODE] To enable real WhatsApp, update .env with real Twilio credentials")
        
        return False, "Test mode - no real WhatsApp sent"
    
    # Try real WhatsApp sending
    try:
        from twilio.rest import Client
        
        client = Client(account_sid, auth_token)
        from_number = whatsapp_settings.get('from_number')
        to_number = f'whatsapp:{application.cellphone_number}'
        
        print(f"\nAttempting to send WhatsApp message...")
        print(f"From: {from_number}")
        print(f"To: {to_number}")
        print(f"Message: {message}")
        
        response = client.messages.create(
            from_=from_number,
            body=message,
            to=to_number
        )
        
        print(f"\nWhatsApp sent successfully!")
        print(f"Message SID: {response.sid}")
        print(f"Status: {response.status}")
        
        return True, "WhatsApp OTP sent successfully"
        
    except Exception as e:
        print(f"\nWhatsApp sending failed: {str(e)}")
        return False, f"WhatsApp OTP failed: {str(e)}"

def test_otp_generation():
    """Test OTP generation functionality"""
    print("\nOTP Generation Test")
    print("=" * 50)
    
    # Test the OTP generation logic from the JavaScript
    import random
    import string
    
    # Generate 6-digit OTP
    otp = random.randint(100000, 999999)
    print(f"Generated OTP: {otp}")
    
    # Test OTP validation
    test_otp = "123456"
    if len(test_otp) == 6 and test_otp.isdigit():
        print(f"Test OTP '{test_otp}' is valid format")
    else:
        print(f"Test OTP '{test_otp}' is invalid format")
    
    return otp

if __name__ == "__main__":
    try:
        # Test OTP generation
        generated_otp = test_otp_generation()
        
        # Test WhatsApp OTP
        success, message = test_otp_whatsapp()
        
        print(f"\n{'=' * 50}")
        print(f"WhatsApp OTP Test Result: {'PASSED' if success else 'FAILED'}")
        print(f"Message: {message}")
        print(f"{'=' * 50}")
        
        if not success:
            print(f"\nTo fix WhatsApp OTP delivery:")
            print(f"1. Get real Twilio credentials from https://www.twilio.com/")
            print(f"2. Update .env file with:")
            print(f"   TWILIO_ACCOUNT_SID=your_real_account_sid")
            print(f"   TWILIO_AUTH_TOKEN=your_real_auth_token")
            print(f"   TWILIO_WHATSAPP_NUMBER=whatsapp:+your_twilio_number")
            print(f"3. Ensure your Twilio number has WhatsApp enabled")
            print(f"4. Restart the Django server")
        
    except Exception as e:
        print(f"\nERROR: {str(e)}")
        import traceback
        traceback.print_exc()
