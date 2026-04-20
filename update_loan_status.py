import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import Loan, LoanDisbursement
from django.utils import timezone

# Get all loans with amount_disbursed > 0 but status not ACTIVE
loans = Loan.objects.filter(
    amount_disbursed__gt=0
).exclude(status='ACTIVE')

print(f"Found {loans.count()} loans to update")

for loan in loans:
    print(f"Loan ID: {loan.id}")
    print(f"  Customer: {loan.customer.first_name} {loan.customer.last_name}")
    print(f"  Current status: {loan.status}")
    print(f"  Amount disbursed: R{loan.amount_disbursed}")
    
    # Check if there's a completed disbursement
    has_completed_disbursement = LoanDisbursement.objects.filter(
        loan=loan,
        status='COMPLETED'
    ).exists()
    
    if has_completed_disbursement:
        loan.status = 'ACTIVE'
        if not loan.disbursement_date:
            loan.disbursement_date = timezone.now()
        loan.save()
        print(f"  Updated to ACTIVE")
    else:
        print(f"  No completed disbursement, skipping")
    print()

print("Update complete")
