import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.models import LoanApplication, Loan

# Check for Msizi Mavundla applications
online_apps = OnlineLoanApplication.objects.filter(
    first_name__icontains='Msizi',
    last_name__icontains='Mavundla'
).order_by('-created_at')

print("=== OnlineLoanApplications for Msizi Mavundla ===")
for app in online_apps:
    print(f"ID {app.id}: {app.first_name} {app.last_name}")
    print(f"  Loan approval: {app.loan_approval}")
    print(f"  Agreement accepted: {app.agreement_accepted}")
    print(f"  Has loan: {hasattr(app, 'loan') and app.loan is not None}")
    if hasattr(app, 'loan') and app.loan:
        print(f"  Loan ID: {app.loan.id}")
        print(f"  Loan status: {app.loan.status}")
        print(f"  Amount disbursed: R{app.loan.amount_disbursed}")
        is_disbursed = app.loan.status in ['DISBURSED', 'ACTIVE'] or app.loan.amount_disbursed > 0
        print(f"  Should be completed: {is_disbursed}")
    print()

# Check for Msizi Mavundla LoanApplications
loan_apps = LoanApplication.objects.filter(
    customer__first_name__icontains='Msizi',
    customer__last_name__icontains='Mavundla'
).order_by('-created_at')

print("=== LoanApplications for Msizi Mavundla ===")
for app in loan_apps:
    print(f"ID {app.id}: {app.customer.first_name} {app.customer.last_name}")
    print(f"  Status: {app.status}")
    print(f"  Agreement accepted: {app.agreement_accepted}")
    print(f"  Purpose: {app.purpose}")
    print(f"  Has loan: {hasattr(app, 'loan') and app.loan is not None}")
    if hasattr(app, 'loan') and app.loan:
        print(f"  Loan ID: {app.loan.id}")
        print(f"  Loan status: {app.loan.status}")
        print(f"  Amount disbursed: R{app.loan.amount_disbursed}")
        is_disbursed = app.loan.status in ['DISBURSED', 'ACTIVE'] or app.loan.amount_disbursed > 0
        print(f"  Should be completed: {is_disbursed}")
    print()

# Check all recent loans
recent_loans = Loan.objects.filter(
    customer__first_name__icontains='Msizi',
    customer__last_name__icontains='Mavundla'
).order_by('-created_at')

print("=== Recent Loans for Msizi Mavundla ===")
for loan in recent_loans:
    print(f"Loan ID: {loan.id}")
    print(f"  Customer: {loan.customer.first_name} {loan.customer.last_name}")
    print(f"  Status: {loan.status}")
    print(f"  Amount disbursed: R{loan.amount_disbursed}")
    print(f"  Principal: R{loan.principal_amount}")
    print()
