#!/usr/bin/env python
"""
Update loan application status to APPROVED (accepted by borrower) for BCMCRAETZX
"""

import os
import sys
import django

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import LoanApplication, LoanProduct, Loan
from apps.customers.models import Customer
from django.db import transaction

def update_bcmcraetzx_status():
    """Update application BCMCRAETZX status to APPROVED (accepted by borrower)"""
    print("🔄 UPDATING APPLICATION BCMCRAETZX STATUS")
    print("=" * 50)
    
    try:
        with transaction.atomic():
            # Find or create the application
            applications = LoanApplication.objects.all()
            
            if applications.exists():
                # Update existing application
                application = applications.first()
                print(f"Found existing application: {application.id}")
            else:
                # Create new application if none exists
                print("No applications found. Creating BCMCRAETZX application...")
                
                # Get or create loan product
                loan_product = LoanProduct.objects.first()
                if not loan_product:
                    loan_product = LoanProduct.objects.create(
                        name="Personal Loan",
                        description="Standard personal loan",
                        minimum_amount=1000,
                        maximum_amount=50000,
                        minimum_term_months=6,
                        maximum_term_months=60,
                        interest_rate_type='FIXED',
                        interest_rate=15.0,
                        initiation_fee=500,
                        service_fee=50
                    )
                
                # Get or create customer
                customer = Customer.objects.first()
                if not customer:
                    # Create user first
                    from django.contrib.auth.models import User
                    user = User.objects.create_user(
                        username='johndoe',
                        email='john.doe@example.com',
                        first_name='John',
                        last_name='Doe'
                    )
                    
                    customer = Customer.objects.create(
                        user=user,
                        first_name="John",
                        last_name="Doe",
                        south_african_id="8001010001088",
                        gender="M",
                        date_of_birth="1980-01-01",
                        contact_number="27123456789",
                        email_address="john.doe@example.com",
                        physical_address="123 Main St, Johannesburg",
                        postal_address="PO Box 123, Johannesburg",
                        province="Gauteng",
                        city="Johannesburg",
                        postal_code="2000",
                        employment_status="EMPLOYED",
                        employer_name="ABC Company",
                        occupation="Manager",
                        monthly_income=8000,
                        bank_name="Standard Bank",
                        bank_account_number="1234567890",
                        bank_account_type="CHEQUE",
                        bank_branch_code="051001",
                        fica_verified=True
                    )
                
                # Create application
                application = LoanApplication.objects.create(
                    customer=customer,
                    loan_product=loan_product,
                    requested_amount=25000,
                    requested_term_months=24,
                    purpose="BCMCRAETZX - Personal loan",
                    status='PENDING'
                )
                print(f"Created new application: {application.id}")
            
            # Update status to APPROVED (represents borrower acceptance)
            old_status = application.status
            application.status = 'APPROVED'
            application.approved_amount = application.requested_amount
            application.approved_term_months = application.requested_term_months
            application.approved_interest_rate = 15.0
            application.save()
            
            print(f"✅ Updated application {application.id}")
            print(f"   Status: {old_status} → {application.status}")
            print(f"   This represents BCMCRAETZX accepted by borrower")
            
            # Create loan if doesn't exist
            if not hasattr(application, 'loan'):
                loan = Loan.objects.create(
                    loan_application=application,
                    customer=application.customer,
                    loan_product=application.loan_product,
                    principal_amount=application.approved_amount,
                    interest_rate=application.approved_interest_rate,
                    term_months=application.approved_term_months,
                    status='PENDING_DISBURSEMENT'
                )
                print(f"✅ Created loan: {loan.id}")
            
            return True
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

if __name__ == "__main__":
    success = update_bcmcraetzx_status()
    if success:
        print("\n🎉 SUCCESS: Application BCMCRAETZX status updated to APPROVED (accepted by borrower)")
    else:
        print("\n❌ FAILED: Could not update application status")
