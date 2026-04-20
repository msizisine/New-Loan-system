import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import LoanApplication

# Fix LoanApplication ID 7
loan_app = LoanApplication.objects.get(id=7)
loan_app.agreement_accepted = True
loan_app.save()

print(f"Fixed LoanApplication ID 7: agreement_accepted set to True")
print(f"Status: {loan_app.status}")
print(f"Has loan: {hasattr(loan_app, 'loan')}")
if hasattr(loan_app, 'loan') and loan_app.loan:
    print(f"Loan ID: {loan_app.loan.id}")
    print(f"Loan status: {loan_app.loan.status}")
    print(f"Amount disbursed: R{loan_app.loan.amount_disbursed}")
