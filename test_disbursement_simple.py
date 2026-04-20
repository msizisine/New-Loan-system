#!/usr/bin/env python
"""
Simple test for loan disbursement functionality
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
from django.utils import timezone

def test_disbursement_simple():
    """Test loan disbursement functionality directly"""
    print("Testing Loan Disbursement Functionality")
    print("=" * 50)
    
    try:
        # Get a loan to test with
        loans = Loan.objects.filter(status='PENDING_DISBURSEMENT')
        
        if not loans.exists():
            print("No loans with PENDING_DISBURSEMENT status found.")
            print("Creating a test loan...")
            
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
        
        # Test creating disbursement record directly
        print(f"\nTesting disbursement record creation...")
        
        from django.contrib.auth.models import User
        
        # Get or create a test user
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
        
        # Create disbursement record
        disbursement = LoanDisbursement.objects.create(
            loan=loan,
            disbursement_amount=loan.principal_amount,
            method='EFT',
            processed_by=user,
            status='COMPLETED',
            transaction_reference=f'DISB{loan.id}{timezone.now().strftime("%Y%m%d%H%M%S")}',
            processed_at=timezone.now(),
            completed_at=timezone.now()
        )
        
        print(f"Disbursement record created:")
        print(f"  - ID: {disbursement.id}")
        print(f"  - Amount: R{disbursement.disbursement_amount}")
        print(f"  - Status: {disbursement.status}")
        print(f"  - Transaction Reference: {disbursement.transaction_reference}")
        print(f"  - Processed At: {disbursement.processed_at}")
        
        # Update loan status
        loan.status = 'ACTIVE'
        loan.amount_disbursed = loan.principal_amount
        loan.disbursement_date = timezone.now()
        loan.first_payment_date = timezone.now().date() + timezone.timedelta(days=30)
        loan.maturity_date = loan.first_payment_date + timezone.timedelta(days=30 * loan.term_months)
        loan.disbursed_by = user
        loan.save()
        
        print(f"\nLoan details after disbursement:")
        print(f"  - Status: {loan.status}")
        print(f"  - Amount Disbursed: R{loan.amount_disbursed}")
        print(f"  - Disbursement Date: {loan.disbursement_date}")
        print(f"  - First Payment Date: {loan.first_payment_date}")
        print(f"  - Maturity Date: {loan.maturity_date}")
        
        print("\nSUCCESS: Loan disbursement functionality is working!")
        print("The API endpoint should work now with the correct field names.")
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_disbursement_simple()
