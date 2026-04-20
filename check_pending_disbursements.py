import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.models import LoanApplication

# Check OnlineLoanApplication
online_apps = OnlineLoanApplication.objects.filter(
    loan_approval='Approved',
    agreement_accepted=True
).order_by('-created_at')

print(f"OnlineLoanApplication pending disbursements: {online_apps.count()}")
for app in online_apps[:5]:
    print(f"  ID: {app.id}")
    print(f"  Name: {app.first_name} {app.last_name}")
    print(f"  Amount: R{app.required_loan}")
    print(f"  Term: {app.Loan_period} months")
    print(f"  Agreement accepted: {app.agreement_accepted}")
    print(f"  Acceptance method: {app.acceptance_method}")
    print()

# Check LoanApplication
loan_apps = LoanApplication.objects.filter(
    status='APPROVED',
    agreement_accepted=True
).order_by('-created_at')

print(f"LoanApplication pending disbursements: {loan_apps.count()}")
for app in loan_apps[:5]:
    print(f"  ID: {app.id}")
    print(f"  Customer: {app.customer.first_name} {app.customer.last_name}")
    print(f"  Amount: R{app.approved_amount}")
    print(f"  Term: {app.approved_term_months} months")
    print(f"  Agreement accepted: {app.agreement_accepted}")
    print()
