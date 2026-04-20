import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import LoanApplication

# Check LoanApplication ID 7
loan_app = LoanApplication.objects.get(id=7)
print(f"LoanApplication ID: {loan_app.id}")
print(f"Customer: {loan_app.customer.first_name} {loan_app.customer.last_name}")
print(f"Status: {loan_app.status}")
print(f"Agreement accepted: {loan_app.agreement_accepted}")
print(f"Approved amount: R{loan_app.approved_amount}")
print(f"Purpose: {loan_app.purpose}")
print(f"Has loan: {hasattr(loan_app, 'loan')}")
if hasattr(loan_app, 'loan') and loan_app.loan:
    print(f"Loan ID: {loan_app.loan.id}")
    print(f"Loan status: {loan_app.loan.status}")
    print(f"Amount disbursed: R{loan_app.loan.amount_disbursed}")
