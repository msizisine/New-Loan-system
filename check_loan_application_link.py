import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import LoanApplication, Loan

# Check LoanApplication ID 3
loan_app = LoanApplication.objects.get(id=3)
print(f"LoanApplication ID: {loan_app.id}")
print(f"Customer: {loan_app.customer.first_name} {loan_app.customer.last_name}")
print(f"Status: {loan_app.status}")
print(f"Agreement accepted: {loan_app.agreement_accepted}")
print(f"Approved amount: R{loan_app.approved_amount}")
print(f"Has loan: {hasattr(loan_app, 'loan')}")
if hasattr(loan_app, 'loan') and loan_app.loan:
    print(f"Loan ID: {loan_app.loan.id}")
    print(f"Loan status: {loan_app.loan.status}")
    print(f"Amount disbursed: R{loan_app.loan.amount_disbursed}")
print()

# Check Loan ID 6
loan = Loan.objects.get(id=6)
print(f"Loan ID: {loan.id}")
print(f"Customer: {loan.customer.first_name} {loan.customer.last_name}")
print(f"Status: {loan.status}")
print(f"Amount disbursed: R{loan.amount_disbursed}")
print(f"Loan Application ID: {loan.loan_application.id}")
print()

# Check if the loan application has the loan attribute
print(f"LoanApplication {loan.loan_application.id} has loan: {hasattr(loan.loan_application, 'loan')}")
if hasattr(loan.loan_application, 'loan') and loan.loan_application.loan:
    print(f"Loan ID from application: {loan.loan_application.loan.id}")
