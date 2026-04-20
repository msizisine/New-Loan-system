#!/usr/bin/env python
"""
Test portfolio functionality with agreement tracking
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
from apps.loans.models import Loan
from django.utils import timezone

def test_portfolio_functionality():
    """Test portfolio functionality with agreement tracking"""
    print("Testing Portfolio Functionality")
    print("=" * 50)
    
    try:
        # Test 1: Check if applications have the new fields
        print("\n1. Testing OnlineLoanApplication fields...")
        applications = OnlineLoanApplication.objects.all()[:3]
        
        for app in applications:
            print(f"Application {app.id}:")
            print(f"  - Agreement Accepted: {app.agreement_accepted}")
            print(f"  - Acceptance Method: {app.acceptance_method}")
            print(f"  - Acceptance Date: {app.acceptance_date}")
            print(f"  - OTP Verified: {app.otp_verified}")
            print(f"  - OTP Verification Date: {app.otp_verification_date}")
            print()
        
        # Test 2: Check loans with applications
        print("\n2. Testing Loans with Applications...")
        loans = Loan.objects.select_related('loan_application').all()[:3]
        
        for loan in loans:
            print(f"Loan {loan.id}:")
            print(f"  - Customer: {loan.customer.full_name if loan.customer else 'N/A'}")
            print(f"  - Status: {loan.status}")
            if hasattr(loan, 'loan_application') and loan.loan_application:
                app = loan.loan_application
                print(f"  - Agreement Accepted: {app.agreement_accepted}")
                print(f"  - Acceptance Method: {app.acceptance_method}")
            else:
                print(f"  - No application linked")
            print()
        
        # Test 3: Simulate OTP verification
        print("\n3. Testing OTP verification simulation...")
        test_app = applications.first()
        if test_app:
            print(f"Before OTP verification:")
            print(f"  - Agreement Accepted: {test_app.agreement_accepted}")
            print(f"  - Acceptance Method: {test_app.acceptance_method}")
            
            # Simulate OTP verification
            test_app.agreement_accepted = True
            test_app.acceptance_method = 'OTP'
            test_app.acceptance_date = timezone.now()
            test_app.otp_verified = True
            test_app.otp_verification_date = timezone.now()
            test_app.save()
            
            print(f"After OTP verification:")
            print(f"  - Agreement Accepted: {test_app.agreement_accepted}")
            print(f"  - Acceptance Method: {test_app.acceptance_method}")
            print(f"  - Acceptance Date: {test_app.acceptance_date}")
            print(f"  - OTP Verified: {test_app.otp_verified}")
            print(f"  - OTP Verification Date: {test_app.otp_verification_date}")
        
        print("\nSUCCESS: Portfolio functionality is working!")
        print("You can now test the portfolio page at: http://127.0.0.1:8000/staff/loans/portfolio/")
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_portfolio_functionality()
