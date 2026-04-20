import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.models import LoanApplication, Loan

# Check all OnlineLoanApplications
online_apps = OnlineLoanApplication.objects.filter(
    loan_approval='Approved',
    agreement_accepted=True
).order_by('-created_at')

print("=== OnlineLoanApplications ===")
for a in online_apps:
    has_loan = hasattr(a, 'loan') and a.loan
    if has_loan:
        is_disbursed = a.loan.status == 'DISBURSED' or a.loan.amount_disbursed > 0
        print(f"ID {a.id}: {a.first_name} {a.last_name}")
        print(f"  Has loan: Yes (ID {a.loan.id})")
        print(f"  Loan status: {a.loan.status}")
        print(f"  Amount disbursed: R{a.loan.amount_disbursed}")
        print(f"  Should be completed: {is_disbursed}")
    else:
        print(f"ID {a.id}: {a.first_name} {a.last_name}")
        print(f"  Has loan: No")
        print(f"  Should be pending: True")
    print()

# Check all LoanApplications
loan_apps = LoanApplication.objects.filter(
    status='APPROVED',
    agreement_accepted=True
).order_by('-created_at')

print("=== LoanApplications ===")
for a in loan_apps:
    has_loan = hasattr(a, 'loan') and a.loan
    if has_loan:
        is_disbursed = a.loan.status == 'DISBURSED' or a.loan.amount_disbursed > 0
        print(f"ID {a.id}: {a.customer.first_name} {a.customer.last_name}")
        print(f"  Has loan: Yes (ID {a.loan.id})")
        print(f"  Loan status: {a.loan.status}")
        print(f"  Amount disbursed: R{a.loan.amount_disbursed}")
        print(f"  Should be completed: {is_disbursed}")
    else:
        print(f"ID {a.id}: {a.customer.first_name} {a.customer.last_name}")
        print(f"  Has loan: No")
        print(f"  Should be pending: True")
    print()
