import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.models import LoanApplication, Loan, LoanDisbursement
from django.utils import timezone
from datetime import timedelta

# Check recent loans (last 10 minutes)
recent_time = timezone.now() - timedelta(minutes=10)
recent_loans = Loan.objects.filter(created_at__gte=recent_time).order_by('-created_at')

print(f"=== Recent Loans (last 10 minutes) ===")
for loan in recent_loans:
    print(f"Loan ID: {loan.id}")
    print(f"  Customer: {loan.customer.first_name} {loan.customer.last_name}")
    print(f"  Status: {loan.status}")
    print(f"  Amount disbursed: R{loan.amount_disbursed}")
    print(f"  Created: {loan.created_at}")
    print()

# Check recent disbursements
recent_disbursements = LoanDisbursement.objects.filter(created_at__gte=recent_time).order_by('-created_at')
print(f"=== Recent Disbursements (last 10 minutes) ===")
for disb in recent_disbursements:
    print(f"Disbursement ID: {disb.id}")
    print(f"  Loan ID: {disb.loan.id}")
    print(f"  Amount: R{disb.disbursement_amount}")
    print(f"  Status: {disb.status}")
    print(f"  Method: {disb.method}")
    print(f"  Created: {disb.created_at}")
    print()

# Check all loans with amount_disbursed > 0
disbursed_loans = Loan.objects.filter(amount_disbursed__gt=0).order_by('-created_at')
print(f"=== All Loans with amount_disbursed > 0 ===")
for loan in disbursed_loans:
    print(f"Loan ID: {loan.id}")
    print(f"  Customer: {loan.customer.first_name} {loan.customer.last_name}")
    print(f"  Status: {loan.status}")
    print(f"  Amount disbursed: R{loan.amount_disbursed}")
    print()
