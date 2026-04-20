import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.payments.models import PaymentMethod

# Check all payment methods
all_methods = PaymentMethod.objects.all()
print(f"Total payment methods: {all_methods.count()}")
for method in all_methods:
    print(f"ID: {method.id}")
    print(f"  Name: {method.name}")
    print(f"  Method type: {method.method_type}")
    print(f"  Is active: {method.is_active}")
    print()

# Check active payment methods with EFT or CASH_DEPOSIT
active_methods = PaymentMethod.objects.filter(
    is_active=True,
    method_type__in=['EFT', 'CASH_DEPOSIT']
)
print(f"Active EFT/CASH payment methods: {active_methods.count()}")
for method in active_methods:
    print(f"ID: {method.id}")
    print(f"  Name: {method.name}")
    print(f"  Method type: {method.method_type}")
