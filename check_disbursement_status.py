import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.models import LoanApplication, Loan

# Check OnlineLoanApplication ID 4
app = OnlineLoanApplication.objects.get(id=4)
print(f"OnlineLoanApplication ID: {app.id}")
print(f"Name: {app.first_name} {app.last_name}")
print(f"Loan approval: {app.loan_approval}")
print(f"Agreement accepted: {app.agreement_accepted}")
print(f"Has loan: {app.loan is not None}")
if app.loan:
    print(f"Loan ID: {app.loan.id}")
    print(f"Loan status: {app.loan.status}")
    print(f"Amount disbursed: R{app.loan.amount_disbursed}")
print()

# Check if it should be in pending or completed
has_disbursed_loan = False
if hasattr(app, 'loan') and app.loan:
    if app.loan.status == 'DISBURSED' or app.loan.amount_disbursed > 0:
        has_disbursed_loan = True

print(f"Should be in completed: {has_disbursed_loan}")
print()

# Check all OnlineLoanApplications
online_apps = OnlineLoanApplication.objects.filter(
    loan_approval='Approved',
    agreement_accepted=True
).order_by('-created_at')

print(f"Total OnlineLoanApplications approved with agreement accepted: {online_apps.count()}")
for a in online_apps:
    has_loan = hasattr(a, 'loan') and a.loan
    if has_loan:
        is_disbursed = a.loan.status == 'DISBURSED' or a.loan.amount_disbursed > 0
        print(f"  ID {a.id}: {a.first_name} {a.last_name} - Has loan: {has_loan}, Disbursed: {is_disbursed}")
    else:
        print(f"  ID {a.id}: {a.first_name} {a.last_name} - Has loan: {has_loan}")
