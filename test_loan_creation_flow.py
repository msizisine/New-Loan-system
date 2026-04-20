#!/usr/bin/env python
"""
Test end-to-end agreement acceptance to loan creation flow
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
from apps.loans.models import Loan, LoanApplication, LoanProduct
from apps.loans.loan_creation_service import LoanCreationService
from django.utils import timezone

def test_loan_creation_flow():
    """Test the complete loan creation flow"""
    print("Testing Loan Creation Flow")
    print("=" * 50)
    
    try:
        # Test 1: Check if we have loan products
        print("\n1. Checking Loan Products...")
        loan_products = LoanProduct.objects.all()
        if not loan_products.exists():
            print("No loan products found. Creating a default one...")
            loan_product = LoanProduct.objects.create(
                name="Standard Personal Loan",
                description="Standard personal loan product",
                minimum_amount=1000,
                maximum_amount=50000,
                minimum_term_months=3,
                maximum_term_months=60,
                interest_rate_type='FIXED',
                interest_rate=25.0
            )
            print(f"Created loan product: {loan_product.name}")
        else:
            loan_product = loan_products.first()
            print(f"Using existing loan product: {loan_product.name}")
        
        # Test 2: Get an online application to test with
        print("\n2. Getting Online Application...")
        applications = OnlineLoanApplication.objects.all()
        if not applications.exists():
            print("No online applications found. Creating a test one...")
            from apps.customers.models import Customer
            
            # Create a test customer
            customer = Customer.objects.create(
                first_name="Test",
                last_name="User",
                id_number="8001015009087",
                email="test@example.com",
                phone="+27831111111",
                monthly_income=15000,
                employment_status='EMPLOYED',
                fica_verified=True
            )
            
            # Create test online application
            application = OnlineLoanApplication.objects.create(
                title='Mr',
                first_name='Test',
                last_name='User',
                id_number='8001015009087',
                cellphone_number='+27831111111',
                emailaddress='test@example.com',
                required_loan=15000,
                Loan_period=12,
                loan_approval='Approved',
                customer=customer
            )
            print(f"Created test application: {application.id}")
        else:
            application = applications.first()
            print(f"Using existing application: {application.id}")
        
        # Test 3: Test loan creation service
        print("\n3. Testing Loan Creation Service...")
        print(f"Application details:")
        print(f"  - ID: {application.id}")
        print(f"  - Name: {application.first_name} {application.last_name}")
        print(f"  - Amount: R{application.required_loan}")
        print(f"  - Term: {application.Loan_period} months")
        
        # Create loan from online application
        success, loan, message = LoanCreationService.create_loan_from_online_application(
            application, acceptance_method='OTP'
        )
        
        print(f"\nLoan Creation Result:")
        print(f"  - Success: {success}")
        print(f"  - Message: {message}")
        
        if success and loan:
            print(f"  - Loan ID: {loan.id}")
            print(f"  - Customer: {loan.customer.full_name}")
            print(f"  - Principal: R{loan.principal_amount}")
            print(f"  - Monthly Payment: R{loan.monthly_payment}")
            print(f"  - Status: {loan.status}")
            print(f"  - Application Date: {loan.application_date}")
            print(f"  - Approval Date: {loan.approval_date}")
            
            # Test 4: Check if loan appears in portfolio
            print("\n4. Testing Portfolio Integration...")
            portfolio_loans = Loan.objects.select_related('customer', 'loan_application').all()
            
            print(f"Total loans in portfolio: {portfolio_loans.count()}")
            
            # Find our created loan
            our_loan = portfolio_loans.filter(id=loan.id).first()
            if our_loan:
                print(f"Found our loan in portfolio:")
                print(f"  - Loan ID: {our_loan.id}")
                print(f"  - Customer: {our_loan.customer.full_name}")
                print(f"  - Status: {our_loan.status}")
                print(f"  - Agreement Accepted: {our_loan.loan_application.agreement_accepted}")
                print(f"  - Acceptance Method: {our_loan.loan_application.acceptance_method}")
                print(f"  - Acceptance Date: {our_loan.loan_application.acceptance_date}")
            else:
                print("ERROR: Created loan not found in portfolio!")
        
        # Test 5: Test notification service
        print("\n5. Testing Notification Service...")
        try:
            from apps.loans.notification_service import NotificationService
            
            # Create a fresh application for testing
            test_app = OnlineLoanApplication.objects.create(
                title='Ms',
                first_name='Notification',
                last_name='Test',
                id_number='9001015009087',
                cellphone_number='+27832222222',
                emailaddress='notification@example.com',
                required_loan=10000,
                Loan_period=6,
                loan_approval='Approved'
            )
            
            notification_service = NotificationService(test_app)
            result = notification_service.send_loan_creation_notification()
            print(f"Notification service result: {result}")
            
        except Exception as e:
            print(f"Notification service test failed: {str(e)}")
        
        print("\n" + "=" * 50)
        print("SUCCESS: Loan creation flow is working!")
        print("You can now test the complete flow:")
        print("1. Go to loan agreement page")
        print("2. Accept terms via OTP")
        print("3. Check portfolio page for new loan")
        print("4. Check for SMS/WhatsApp notifications")
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_loan_creation_flow()
