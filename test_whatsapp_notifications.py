#!/usr/bin/env python
"""
Test WhatsApp notification functionality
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
from apps.loans.models import LoanApplication
from django.conf import settings

def test_whatsapp_notifications():
    """Test WhatsApp notification functionality"""
    print("WhatsApp Notification Test")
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
    applications = LoanApplication.objects.all()
    if not applications.exists():
        print("\nNo loan applications found. Creating test application...")
        from apps.loans.models import LoanProduct, Customer
        from django.contrib.auth.models import User
        
        # Create test data if needed
        user = User.objects.first()
        if not user:
            user = User.objects.create_user('testuser', 'test@example.com', 'password')
        
        customer = Customer.objects.first()
        if not customer:
            customer = Customer.objects.create(
                user=user,
                first_name="Test",
                last_name="User",
                south_african_id="8001010001088",
                gender="M",
                date_of_birth="1980-01-01",
                contact_number="+27831111111",
                email_address="test@example.com",
                physical_address="123 Test St",
                postal_address="PO Box 123",
                province="Gauteng",
                city="Johannesburg",
                postal_code="2000",
                employment_status="EMPLOYED",
                employer_name="Test Company",
                occupation="Tester",
                monthly_income=8000,
                bank_name="Test Bank",
                bank_account_number="1234567890",
                bank_account_type="CHEQUE",
                bank_branch_code="051001"
            )
        
        loan_product = LoanProduct.objects.first()
        if not loan_product:
            loan_product = LoanProduct.objects.create(
                name="Test Loan",
                description="Test loan product",
                minimum_amount=1000,
                maximum_amount=50000,
                minimum_term_months=6,
                maximum_term_months=60,
                interest_rate_type='FIXED',
                interest_rate=15.0,
                initiation_fee=500,
                service_fee=50
            )
        
        application = LoanApplication.objects.create(
            customer=customer,
            loan_product=loan_product,
            requested_amount=25000,
            requested_term_months=24,
            purpose="Test loan",
            status='APPROVED',
            approved_amount=25000,
            approved_term_months=24,
            approved_interest_rate=15.0
        )
        print(f"Created test application: {application.id}")
    else:
        application = applications.first()
        print(f"Using existing application: {application.id}")
    
    # Test WhatsApp notification
    print(f"\nTesting WhatsApp notification for application {application.id}...")
    
    notification_service = NotificationService(application)
    
    # Test approval notification (includes WhatsApp)
    success, message = notification_service.send_approval_notification()
    
    print(f"\nWhatsApp Test Result:")
    print(f"Success: {success}")
    print(f"Message: {message}")
    
    return success

if __name__ == "__main__":
    try:
        success = test_whatsapp_notifications()
        print(f"\n{'=' * 50}")
        print(f"WhatsApp notification test: {'PASSED' if success else 'FAILED'}")
        print(f"{'=' * 50}")
    except Exception as e:
        print(f"\nERROR: {str(e)}")
        import traceback
        traceback.print_exc()
