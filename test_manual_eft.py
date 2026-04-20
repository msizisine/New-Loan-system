"""
Test script to verify manual EFT disbursement functionality
"""
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import Loan, LoanDisbursement, LoanProduct, LoanApplication
from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.payment_services import ManualEFTService
from apps.customers.models import Customer
from django.contrib.auth.models import User
from decimal import Decimal

def test_manual_eft_disbursement():
    """Test manual EFT disbursement flow"""
    print("=" * 60)
    print("TESTING MANUAL EFT DISBURSEMENT")
    print("=" * 60)
    
    try:
        # Get or create a test user
        user, created = User.objects.get_or_create(
            username='test_staff',
            defaults={
                'email': 'test@example.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            user.set_password('testpass123')
            user.save()
            print(f"✓ Created test user: {user.username}")
        else:
            print(f"✓ Using existing user: {user.username}")
        
        # Get or create a loan product
        loan_product = LoanProduct.objects.first()
        if not loan_product:
            loan_product = LoanProduct.objects.create(
                name='Test Product',
                interest_rate=Decimal('0.15'),
                min_amount=Decimal('1000'),
                max_amount=Decimal('50000'),
                min_term_months=3,
                max_term_months=60
            )
            print(f"✓ Created loan product: {loan_product.name}")
        else:
            print(f"✓ Using existing loan product: {loan_product.name}")
        
        # Get or create a customer
        customer, created = Customer.objects.get_or_create(
            south_african_id='9001011234087',
            defaults={
                'user': user,
                'first_name': 'Test',
                'last_name': 'Customer',
                'gender': 'M',
                'date_of_birth': django.utils.timezone.now().date() - django.utils.timezone.timedelta(days=365*30),
                'contact_number': '0821234567',
                'email_address': 'testcustomer@example.com',
                'physical_address': '123 Test Street, Test City',
                'province': 'Gauteng',
                'city': 'Johannesburg',
                'postal_code': '2001',
                'employment_status': 'EMPLOYED',
                'employer_name': 'Test Company',
                'occupation': 'Tester',
                'monthly_income': Decimal('15000'),
                'bank_name': 'FNB',
                'bank_account_number': '1234567890',
                'bank_account_type': 'CHEQUE',
                'bank_branch_code': '250655'
            }
        )
        if created:
            print(f"✓ Created customer: {customer.full_name}")
        else:
            print(f"✓ Using existing customer: {customer.full_name}")
        
        # Calculate loan details
        principal_amount = Decimal('10000')
        term_months = 12
        interest_rate = loan_product.interest_rate
        monthly_payment = loan_product.calculate_monthly_payment(principal_amount, term_months)
        total_repayment = monthly_payment * term_months
        initiation_fee = min(principal_amount * Decimal('0.10'), Decimal('1000'))
        
        print(f"\n✓ Loan details:")
        print(f"  - Principal: R {principal_amount:,.2f}")
        print(f"  - Initiation Fee: R {initiation_fee:,.2f}")
        print(f"  - Total to disburse: R {principal_amount + initiation_fee:,.2f}")
        print(f"  - Monthly payment: R {monthly_payment:,.2f}")
        print(f"  - Term: {term_months} months")
        
        # Create loan application first
        loan_application = LoanApplication.objects.create(
            customer=customer,
            loan_product=loan_product,
            requested_amount=principal_amount,
            requested_term_months=term_months,
            purpose='Test loan',
            status='APPROVED',
            approved_amount=principal_amount,
            approved_term_months=term_months,
            approved_interest_rate=interest_rate,
            reviewed_by=user
        )
        print(f"\n✓ Created loan application with ID: {loan_application.id}")
        
        # Create loan with APPROVED status
        loan = Loan.objects.create(
            loan_application=loan_application,
            customer=customer,
            loan_product=loan_product,
            principal_amount=principal_amount,
            term_months=term_months,
            interest_rate=interest_rate,
            monthly_payment=monthly_payment,
            total_repayment=total_repayment,
            initiation_fee=initiation_fee,
            balance_outstanding=principal_amount + initiation_fee,
            status='APPROVED',
            amount_disbursed=Decimal('0'),
            approval_date=django.utils.timezone.now()
        )
        print(f"\n✓ Created loan with ID: {loan.id}")
        print(f"  - Status: {loan.status}")
        print(f"  - Amount disbursed: R {loan.amount_disbursed:,.2f}")
        
        # Create LoanDisbursement record
        disbursement = LoanDisbursement.objects.create(
            loan=loan,
            disbursement_amount=principal_amount + initiation_fee,
            method='EFT',
            bank_name=customer.bank_name,
            bank_account_number=customer.bank_account_number,
            bank_account_type=customer.bank_account_type,
            bank_branch_code=customer.bank_branch_code,
            bank_account_holder=customer.full_name,
            transaction_reference='TEST-EFT-001',
            status='PENDING',
            processed_by=user
        )
        print(f"\n✓ Created disbursement with ID: {disbursement.id}")
        print(f"  - Status: {disbursement.status}")
        print(f"  - Amount: R {disbursement.disbursement_amount:,.2f}")
        print(f"  - Method: {disbursement.method}")
        
        # Process the disbursement using ManualEFTService
        print(f"\n✓ Processing disbursement via ManualEFTService...")
        eft_service = ManualEFTService()
        result = eft_service.confirm_disbursement(
            disbursement=disbursement,
            processed_by_user=user,
            notes='Test disbursement'
        )
        
        if result.get('success'):
            print(f"✓ Disbursement confirmed successfully!")
        else:
            print(f"✗ Disbursement confirmation failed: {result.get('message')}")
        
        # Refresh objects from database
        loan.refresh_from_db()
        disbursement.refresh_from_db()
        
        print(f"\n✓ After confirmation:")
        print(f"  - Disbursement status: {disbursement.status}")
        print(f"  - Disbursement completed at: {disbursement.completed_at}")
        print(f"  - Loan status: {loan.status}")
        print(f"  - Loan amount disbursed: R {loan.amount_disbursed:,.2f}")
        print(f"  - Loan disbursement date: {loan.disbursement_date}")
        print(f"  - Loan first payment date: {loan.first_payment_date}")
        print(f"  - Loan maturity date: {loan.maturity_date}")
        
        # Check for initiation fee charge
        from apps.loans.models_charges import MonthlyCharge
        initiation_charges = MonthlyCharge.objects.filter(
            loan=loan,
            charge_type='INITIATION_FEE'
        )
        
        print(f"\n✓ Initiation fee charges: {initiation_charges.count()}")
        if initiation_charges.exists():
            for charge in initiation_charges:
                print(f"  - Charge ID: {charge.id}")
                print(f"  - Amount: R {charge.charge_amount:,.2f}")
                print(f"  - Status: {charge.status}")
                print(f"  - Reference: {charge.reference_number}")
        
        # Verify expectations
        print(f"\n" + "=" * 60)
        print("VERIFICATION")
        print("=" * 60)
        
        success = True
        
        if disbursement.status != 'COMPLETED':
            print(f"✗ Disbursement status is {disbursement.status}, expected COMPLETED")
            success = False
        else:
            print(f"✓ Disbursement status is COMPLETED")
        
        if loan.status != 'ACTIVE':
            print(f"✗ Loan status is {loan.status}, expected ACTIVE")
            success = False
        else:
            print(f"✓ Loan status is ACTIVE")
        
        if loan.amount_disbursed != (principal_amount + initiation_fee):
            print(f"✗ Loan amount disbursed is R {loan.amount_disbursed:,.2f}, expected R {principal_amount + initiation_fee:,.2f}")
            success = False
        else:
            print(f"✓ Loan amount disbursed is correct")
        
        if not initiation_charges.exists():
            print(f"✗ No initiation fee charge found")
            success = False
        else:
            print(f"✓ Initiation fee charge created")
        
        if success:
            print(f"\n" + "=" * 60)
            print("✓ ALL TESTS PASSED!")
            print("=" * 60)
        else:
            print(f"\n" + "=" * 60)
            print("✗ SOME TESTS FAILED")
            print("=" * 60)
        
        # Cleanup
        print(f"\nCleaning up test data...")
        disbursement.delete()
        loan.delete()
        print(f"✓ Test data cleaned up")
        
        return success
        
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    test_manual_eft_disbursement()
