import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.models import Loan, LoanProduct, LoanApplication, LoanDisbursement
from apps.customers.models import Customer
from django.contrib.auth.models import User
from decimal import Decimal
from datetime import datetime

# Get the pending application
application = OnlineLoanApplication.objects.get(id=4)
print(f"Application ID: {application.id}")
print(f"Name: {application.first_name} {application.last_name}")
print(f"Amount: R{application.required_loan}")
print(f"Term: {application.Loan_period} months")
print(f"ID Number: {application.id_number}")
print(f"Gender: {application.gender}")
print(f"Address: {application.address_street}, {application.address_town}")
print(f"Email: {application.emailaddress}")
print(f"Phone: {application.cellphone_number}")
print()

# Get or create loan product
loan_product = LoanProduct.objects.first()
if not loan_product:
    print("No loan product found, creating one...")
    loan_product = LoanProduct.objects.create(
        name="Standard Loan",
        interest_rate=25.0,
        max_amount=50000,
        min_amount=1000,
        max_term_months=60,
        min_term_months=3
    )
print(f"Loan Product: {loan_product.name}, Interest Rate: {loan_product.interest_rate}%")
print()

# Try to get existing customer
customer = Customer.objects.filter(
    south_african_id=str(application.id_number)
).first()

if not customer:
    print("Customer does not exist, creating one...")
    # Create User first
    username = f"{application.first_name.lower()}.{application.last_name.lower()}".replace(' ', '')
    counter = 1
    while User.objects.filter(username=username).exists():
        username = f"{username}{counter}"
        counter += 1
    
    import secrets
    password = secrets.token_urlsafe(16)
    user = User.objects.create_user(
        username=username,
        email=application.emailaddress or f"{username}@example.com",
        password=password
    )
    print(f"Created User: {username}")
    
    # Derive date of birth from ID number (YYMMDD format)
    from datetime import date
    id_str = str(application.id_number).zfill(13)
    yy = int(id_str[0:2])
    mm = int(id_str[2:4])
    dd = int(id_str[4:6])
    current_year = datetime.now().year % 100
    century = 1900 if yy <= current_year else 2000
    birth_date = date(century + yy, mm, dd)
    print(f"Derived birth date: {birth_date}")
    
    # Map gender
    gender_map = {'Male': 'M', 'Female': 'F', 'Other': 'M'}
    gender = gender_map.get(application.gender, 'M')
    print(f"Mapped gender: {gender}")
    
    # Create customer with all required fields
    customer = Customer.objects.create(
        user=user,
        first_name=application.first_name,
        last_name=application.last_name,
        south_african_id=str(application.id_number),
        gender=gender,
        date_of_birth=birth_date,
        contact_number=application.cellphone_number or '0000000000',
        email_address=application.emailaddress or f"{username}@example.com",
        physical_address=application.address_street or 'Unknown',
        postal_address=application.address_street or 'Unknown',
        province='Gauteng',  # Default
        city=application.address_town or 'Unknown',
        postal_code=str(application.address_postcode) if application.address_postcode else '0000',
        employment_status='EMPLOYED',  # Default
        employer_name=application.employer_name or 'Unknown',
        occupation='Unknown',
        monthly_income=Decimal(str(application.gross_pay)) if application.gross_pay else Decimal('0'),
        bank_name=application.bank_name or 'Unknown',
        bank_account_number=application.bank_account_number or '0000000000',
        bank_account_type=application.bank_account_type or 'SAVINGS',
        bank_branch_code=application.bank_branch_code or '000000'
    )
    print(f"Created Customer: {customer.first_name} {customer.last_name}")
else:
    print(f"Using existing Customer: {customer.first_name} {customer.last_name}")
print()

# Calculate loan details
principal_amount = application.required_loan
term_months = int(application.Loan_period)
interest_rate = loan_product.interest_rate
monthly_payment = loan_product.calculate_monthly_payment(principal_amount, term_months)
total_repayment = monthly_payment * term_months
initiation_fee = min(principal_amount * Decimal('0.10'), Decimal('1000'))

print(f"Principal: R{principal_amount}")
print(f"Term: {term_months} months")
print(f"Interest Rate: {interest_rate}%")
print(f"Monthly Payment: R{monthly_payment}")
print(f"Total Repayment: R{total_repayment}")
print(f"Initiation Fee: R{initiation_fee}")
print()

# Get a staff user
staff_user = User.objects.filter(is_staff=True).first()
if not staff_user:
    print("No staff user found, creating one...")
    staff_user = User.objects.create_superuser(
        username='admin',
        email='admin@example.com',
        password='admin123'
    )
print(f"Staff user: {staff_user.username}")
print()

# Create loan application
try:
    loan_app = LoanApplication.objects.create(
        customer=customer,
        loan_product=loan_product,
        requested_amount=principal_amount,
        requested_term_months=term_months,
        purpose='Manual EFT Disbursement Test',
        status='APPROVED',
        approved_amount=principal_amount,
        approved_term_months=term_months,
        approved_interest_rate=interest_rate,
        reviewed_by=staff_user
    )
    print(f"Created LoanApplication ID: {loan_app.id}")
except Exception as e:
    print(f"Error creating LoanApplication: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# Create loan
try:
    from django.utils import timezone
    loan = Loan.objects.create(
        loan_application=loan_app,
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
        application_date=application.created_at,
        approval_date=timezone.now()
    )
    print(f"Created Loan ID: {loan.id}")
except Exception as e:
    print(f"Error creating Loan: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# Create disbursement
try:
    disbursement = LoanDisbursement.objects.create(
        loan=loan,
        disbursement_amount=principal_amount + initiation_fee,
        method='EFT',
        bank_name=application.bank_name or 'Unknown',
        bank_account_number=application.bank_account_number or '0000000000',
        bank_account_type=application.bank_account_type or 'SAVINGS',
        bank_branch_code=application.bank_branch_code or '000000',
        bank_account_holder=f"{application.first_name} {application.last_name}",
        transaction_reference='TEST-' + str(loan.id),
        status='PENDING',
        processed_by=staff_user
    )
    print(f"Created LoanDisbursement ID: {disbursement.id}")
    print(f"Disbursement Amount: R{disbursement.disbursement_amount}")
except Exception as e:
    print(f"Error creating LoanDisbursement: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# Try to confirm disbursement using ManualEFTService
try:
    from apps.loans.payment_services import ManualEFTService
    eft_service = ManualEFTService()
    result = eft_service.confirm_disbursement(
        disbursement=disbursement,
        processed_by_user=staff_user,
        notes='Test manual disbursement'
    )
    print(f"\nDisbursement confirmation result:")
    print(f"Success: {result.get('success')}")
    print(f"Message: {result.get('message')}")
    if result.get('success'):
        print(f"\nLoan status after disbursement: {loan.status}")
        print(f"Amount disbursed: R{loan.amount_disbursed}")
        print(f"Balance outstanding: R{loan.balance_outstanding}")
except Exception as e:
    print(f"Error confirming disbursement: {e}")
    import traceback
    traceback.print_exc()

print("\n=== Test Complete ===")
