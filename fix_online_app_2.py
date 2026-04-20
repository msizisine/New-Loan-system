import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.models import Loan

# Get OnlineLoanApplication ID 2
app = OnlineLoanApplication.objects.get(id=2)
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

# Set agreement_accepted=True
app.agreement_accepted = True
app.acceptance_date = app.created_at
app.save()

print("Set agreement_accepted=True for OnlineLoanApplication ID 2")

# If no loan is linked, link the most recent loan for this customer
if not app.loan:
    from apps.customers.models import Customer
    customer = Customer.objects.filter(
        south_african_id=str(app.id_number)
    ).first()
    
    if customer:
        loan = Loan.objects.filter(customer=customer).order_by('-created_at').first()
        if loan:
            app.loan = loan
            app.save()
            print(f"Linked loan {loan.id} to OnlineLoanApplication {app.id}")
        else:
            print("No loan found for this customer")
    else:
        print("No customer found for this application")

print("\n=== After Fix ===")
app = OnlineLoanApplication.objects.get(id=2)
print(f"Agreement accepted: {app.agreement_accepted}")
print(f"Has loan: {app.loan is not None}")
if app.loan:
    print(f"Loan ID: {app.loan.id}")
    print(f"Loan status: {app.loan.status}")
    print(f"Amount disbursed: R{app.loan.amount_disbursed}")
