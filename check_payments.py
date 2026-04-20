import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.payments.models import Payment
from apps.loans.models import Loan

# Check all payments
all_payments = Payment.objects.all()
print(f"Total payments: {all_payments.count()}")
for payment in all_payments:
    print(f"ID: {payment.id}")
    print(f"  Loan: {payment.loan.id} - {payment.loan.customer.first_name} {payment.loan.customer.last_name}")
    print(f"  Amount: R{payment.amount}")
    print(f"  Payment date: {payment.payment_date}")
    print(f"  Status: {payment.status}")
    print(f"  Reference: {payment.reference_number}")
    print()

# Check if there are any active loans
active_loans = Loan.objects.filter(status='ACTIVE')
print(f"Active loans: {active_loans.count()}")
for loan in active_loans:
    print(f"Loan ID: {loan.id}")
    print(f"  Customer: {loan.customer.first_name} {loan.customer.last_name}")
    print(f"  Status: {loan.status}")
    print()
