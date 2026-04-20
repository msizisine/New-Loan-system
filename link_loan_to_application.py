import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.models import Loan
from apps.customers.models import Customer

# Get the OnlineLoanApplication
app = OnlineLoanApplication.objects.get(id=4)
print(f"OnlineLoanApplication ID: {app.id}")
print(f"Name: {app.first_name} {app.last_name}")
print(f"ID Number: {app.id_number}")
print()

# Find the customer
customer = Customer.objects.filter(south_african_id=str(app.id_number)).first()
if customer:
    print(f"Found customer: {customer.first_name} {customer.last_name}")
    
    # Find the loan for this customer
    loan = Loan.objects.filter(customer=customer).order_by('-created_at').first()
    if loan:
        print(f"Found loan ID: {loan.id}")
        print(f"Loan status: {loan.status}")
        print(f"Amount disbursed: R{loan.amount_disbursed}")
        
        # Link the loan to the OnlineLoanApplication
        app.loan = loan
        app.save()
        print(f"Linked loan {loan.id} to OnlineLoanApplication {app.id}")
    else:
        print("No loan found for this customer")
else:
    print("No customer found with this ID number")
