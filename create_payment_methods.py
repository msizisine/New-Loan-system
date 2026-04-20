import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.payments.models import PaymentMethod

# Create EFT payment method
eft_method, created = PaymentMethod.objects.get_or_create(
    name='EFT',
    defaults={
        'method_type': 'EFT',
        'description': 'Electronic Funds Transfer',
        'is_active': True
    }
)
if created:
    print(f"Created EFT payment method")
else:
    print(f"EFT payment method already exists")

# Create CASH payment method
cash_method, created = PaymentMethod.objects.get_or_create(
    name='Cash',
    defaults={
        'method_type': 'CASH_DEPOSIT',
        'description': 'Cash Deposit',
        'is_active': True
    }
)
if created:
    print(f"Created Cash payment method")
else:
    print(f"Cash payment method already exists")

print("\nPayment methods created successfully")
