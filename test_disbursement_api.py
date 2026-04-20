#!/usr/bin/env python
"""
Test loan disbursement API endpoint
"""

import os
import sys
import django

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import Loan, LoanDisbursement
from django.contrib.auth.models import User
from django.test import Client
import json

def test_disbursement_api():
    """Test the disbursement API endpoint"""
    print("Testing Disbursement API")
    print("=" * 50)
    
    try:
        # Create a test user
        user, created = User.objects.get_or_create(
            username='teststaff',
            defaults={
                'first_name': 'Test',
                'last_name': 'Staff',
                'email': 'test@example.com',
                'is_staff': True,
                'is_active': True
            }
        )
        if created:
            user.set_password('testpass123')
            user.save()
            print(f"Created test staff user: {user.username}")
        else:
            print(f"Using existing test staff user: {user.username}")
        
        # Get a loan to test with
        loans = Loan.objects.filter(status='PENDING_DISBURSEMENT')
        if not loans.exists():
            print("No loans with PENDING_DISBURSEMENT status found.")
            print("Creating a test loan...")
            
            # Create a test loan (this would normally be created via the loan creation flow)
            from apps.loans.models import LoanProduct
            from apps.customers.models import Customer
            
            # Get or create loan product
            loan_product = LoanProduct.objects.first()
            if not loan_product:
                print("No loan products found. Please create one first.")
                return
            
            # Get or create customer
            customer = Customer.objects.first()
            if not customer:
                print("No customers found. Please create one first.")
                return
            
            # Create a test loan
            loan = Loan.objects.create(
                principal_amount=10000,
                interest_rate=25.0,
                term_months=12,
                monthly_payment=1000,
                total_repayment=12000,
                status='PENDING_DISBURSEMENT',
                loan_product=loan_product,
                customer=customer
            )
            print(f"Created test loan: {loan.id}")
        else:
            loan = loans.first()
            print(f"Using existing loan: {loan.id}")
        
        print(f"\nLoan details before disbursement:")
        print(f"  - ID: {loan.id}")
        print(f"  - Status: {loan.status}")
        print(f"  - Principal: R{loan.principal_amount}")
        print(f"  - Amount Disbursed: R{loan.amount_disbursed}")
        print(f"  - Disbursement Date: {loan.disbursement_date}")
        
        # Test the API endpoint
        print(f"\nTesting POST /api/loans/{loan.id}/disburse/")
        
        # Create test client
        client = Client()
        
        # Login the user
        client.login(username='teststaff', password='testpass123')
        
        # Make the API call
        response = client.post(
            f'/api/loans/{loan.id}/disburse/',
            content_type='application/json',
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'  # Simulate AJAX
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.content.decode()}")
        
        if response.status_code == 200:
            try:
                data = json.loads(response.content.decode())
                print(f"Success: {data.get('success')}")
                print(f"Message: {data.get('message')}")
                print(f"Loan ID: {data.get('loan_id')}")
                print(f"Disbursement ID: {data.get('disbursement_id')}")
                
                # Check if loan was updated
                updated_loan = Loan.objects.get(id=loan.id)
                print(f"\nLoan details after disbursement:")
                print(f"  - Status: {updated_loan.status}")
                print(f"  - Amount Disbursed: R{updated_loan.amount_disbursed}")
                print(f"  - Disbursement Date: {updated_loan.disbursement_date}")
                
                # Check if disbursement record was created
                disbursement = LoanDisbursement.objects.filter(loan=loan).first()
                if disbursement:
                    print(f"\nDisbursement record created:")
                    print(f"  - ID: {disbursement.id}")
                    print(f"  - Amount: R{disbursement.disbursement_amount}")
                    print(f"  - Status: {disbursement.status}")
                    print(f"  - Transaction Reference: {disbursement.transaction_reference}")
                
                print("\nSUCCESS: Disbursement API is working!")
                print("You can now test the disbursement functionality in the portfolio page.")
                
            except json.JSONDecodeError:
                print(f"ERROR: API returned non-JSON response: {response.content.decode()}")
        else:
            print(f"ERROR: HTTP {response.status_code}")
            print(f"Response: {response.content.decode()}")
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_disbursement_api()
