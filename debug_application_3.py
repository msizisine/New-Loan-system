#!/usr/bin/env python
"""
Debug investigation for application 3 agreement issue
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
from apps.loans.models import Loan, LoanApplication
from apps.customers.models import Customer

def debug_application_3():
    """Debug what's happening with application 3"""
    print("Debug Investigation for Application 3")
    print("=" * 50)
    
    try:
        # Get application 3
        try:
            application = OnlineLoanApplication.objects.get(id=3)
            print(f"Found OnlineLoanApplication 3:")
            print(f"  - Name: {application.first_name} {application.last_name}")
            print(f"  - Email: {application.emailaddress}")
            print(f"  - Phone: {application.cellphone_number}")
            print(f"  - Required Amount: R{application.required_loan}")
            print(f"  - Loan Period: {application.Loan_period} months")
            print(f"  - Loan Approval: {application.loan_approval}")
            print(f"  - Agreement Accepted: {application.agreement_accepted}")
            print(f"  - Acceptance Method: {application.acceptance_method}")
            print(f"  - Acceptance Date: {application.acceptance_date}")
            print(f"  - OTP Verified: {application.otp_verified}")
            print(f"  - OTP Verification Date: {application.otp_verification_date}")
        except OnlineLoanApplication.DoesNotExist:
            print("OnlineLoanApplication 3 not found")
        
        # Check if there are any LoanApplications related to this customer
        if 'application' in locals():
            customer = Customer.objects.filter(
                first_name=application.first_name,
                last_name=application.last_name,
                email_address=application.emailaddress
            ).first()
            
            if customer:
                print(f"\nFound Customer: {customer.id}")
                print(f"  - Name: {customer.full_name}")
                print(f"  - Email: {customer.email_address}")
                print(f"  - Phone: {customer.contact_number}")
                
                # Check for LoanApplications
                loan_apps = LoanApplication.objects.filter(customer=customer)
                print(f"\nLoanApplications for this customer: {loan_apps.count()}")
                
                for loan_app in loan_apps:
                    print(f"  - Loan App ID: {loan_app.id}")
                    print(f"    - Status: {loan_app.status}")
                    print(f"    - Amount: R{loan_app.requested_amount}")
                    print(f"    - Agreement Accepted: {loan_app.agreement_accepted}")
                    print(f"    - Acceptance Method: {loan_app.acceptance_method}")
                    print(f"    - Acceptance Date: {loan_app.acceptance_date}")
                    
                    # Check for loans
                    try:
                        loan = loan_app.loan
                        print(f"    - Loan ID: {loan.id}")
                        print(f"      - Status: {loan.status}")
                        print(f"      - Principal: R{loan.principal_amount}")
                        print(f"      - Amount Disbursed: R{loan.amount_disbursed}")
                        print(f"      - Disbursement Date: {loan.disbursement_date}")
                        print(f"      - First Payment Date: {loan.first_payment_date}")
                    except Loan.DoesNotExist:
                        print(f"    - No loan found for this application")
            else:
                print("No customer found matching application details")
        
        # Check all loans for any application with ID 3
        print(f"\nChecking all loans...")
        all_loans = Loan.objects.all()
        print(f"Total loans in system: {all_loans.count()}")
        
        for loan in all_loans:
            if hasattr(loan, 'loan_application') and loan.loan_application:
                app = loan.loan_application
                print(f"Loan {loan.id}:")
                print(f"  - Customer: {loan.customer.full_name}")
                print(f"  - Status: {loan.status}")
                print(f"  - Application ID: {app.id}")
                print(f"  - Application Status: {app.status}")
                print(f"  - Agreement Accepted: {app.agreement_accepted}")
                
                # Check if this could be related to application 3
                if 'application' in locals():
                    if (loan.customer.first_name == application.first_name and 
                        loan.customer.last_name == application.last_name and
                        loan.customer.email_address == application.emailaddress):
                        print(f"  - MATCHES Application 3 customer!")
        
        # Check the agreement page logic
        print(f"\nAgreement Page Logic Check:")
        if 'application' in locals():
            print(f"Application 3 agreement_accepted: {application.agreement_accepted}")
            if application.agreement_accepted:
                print("Should redirect to agreement accepted page")
                print(f"Redirect URL: /staff/loans/agreement/3/accepted/")
            else:
                print("Should show normal agreement page")
                print(f"URL: /staff/loans/agreement/3/")
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_application_3()
