import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_charges import ChargeConfiguration
from decimal import Decimal
from datetime import date

# Check if configurations already exist
existing_configs = ChargeConfiguration.objects.count()
print(f"Existing charge configurations: {existing_configs}")

if existing_configs == 0:
    # Populate from NCR configurations
    configs_to_create = [
        {
            'config_type': 'INTEREST_RATE',
            'value': Decimal('24.5'),  # NCR max for unsecured credit (annual)
            'description': 'Default interest rate for unsecured loans (NCR compliant)',
            'applies_to_new_loans': True,
            'applies_to_existing_loans': True,
            'effective_from': date.today(),
        },
        {
            'config_type': 'SERVICE_FEE',
            'value': Decimal('50.0'),  # Monthly service fee
            'description': 'Monthly service fee for loan administration',
            'applies_to_new_loans': True,
            'applies_to_existing_loans': True,
            'effective_from': date.today(),
        },
        {
            'config_type': 'INSURANCE_RATE',
            'value': Decimal('1.0'),  # 1% of outstanding balance
            'description': 'Insurance premium rate (percentage of outstanding balance)',
            'applies_to_new_loans': True,
            'applies_to_existing_loans': True,
            'effective_from': date.today(),
        },
        {
            'config_type': 'LATE_FEE_RATE',
            'value': Decimal('5.0'),  # 5% of monthly installment
            'description': 'Late payment fee rate (percentage of monthly installment)',
            'applies_to_new_loans': True,
            'applies_to_existing_loans': True,
            'effective_from': date.today(),
        },
        {
            'config_type': 'PENALTY_RATE',
            'value': Decimal('10.0'),  # 10% of overdue amount
            'description': 'Penalty fee rate for serious arrears',
            'applies_to_new_loans': True,
            'applies_to_existing_loans': True,
            'effective_from': date.today(),
        },
    ]

    for config_data in configs_to_create:
        ChargeConfiguration.objects.create(**config_data)
        print(f"Created: {config_data['config_type']} - {config_data['value']}")

    print(f"\nTotal charge configurations created: {len(configs_to_create)}")
else:
    print("Charge configurations already exist. Skipping creation.")
