#!/usr/bin/env python
"""
Test email delivery with updated credentials
"""

import os
import sys
import django

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.notification_service import NotificationService

def test_real_email():
    """Test email delivery with updated credentials"""
    print("Testing email delivery with updated credentials...")
    
    try:
        # Get the specific application
        app = OnlineLoanApplication.objects.get(id=2)
        print(f"Application: {app.account_number}")
        print(f"Borrower Email: {app.emailaddress}")
        print(f"Borrower Phone: {app.cellphone_number}")
        print(f"Loan Amount: R{app.required_loan}")
        
        # Check email configuration
        from django.conf import settings
        print(f"\nEmail Configuration:")
        print(f"  Backend: {settings.EMAIL_BACKEND}")
        print(f"  Host: {settings.EMAIL_HOST}")
        print(f"  Port: {settings.EMAIL_PORT}")
        print(f"  User: {settings.EMAIL_HOST_USER}")
        print(f"  From: {settings.DEFAULT_FROM_EMAIL}")
        print(f"  Use TLS: {settings.EMAIL_USE_TLS}")
        
        # Test notification service
        notification_service = NotificationService(app)
        
        print("\nSending approval notification to borrower...")
        success, message = notification_service.send_approval_notification()
        
        if success:
            print("✅ Approval notification sent successfully!")
            print(f"  Message: {message}")
            print(f"  Sent to: {app.emailaddress}")
        else:
            print("❌ Approval notification failed")
            print(f"  Error: {message}")
        
        return success
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_real_email()
    print(f"\nEmail delivery test {'PASSED' if success else 'FAILED'}")
    sys.exit(0 if success else 1)
