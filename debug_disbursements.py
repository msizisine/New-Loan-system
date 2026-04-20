import django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import LoanApplication, Loan
from apps.loans.models_extended import OnlineLoanApplication

# Check Online App 4 specifically
print('=== Online App 4 Details ===')
app4 = OnlineLoanApplication.objects.get(id=4)
print(f'ID: {app4.id}')
print(f'First Name: {app4.first_name}')
print(f'Last Name: {app4.last_name}')
print(f'agreement_accepted: {app4.agreement_accepted}')
print(f'acceptance_method: {app4.acceptance_method}')
print(f'acceptance_date: {app4.acceptance_date}')
print(f'otp_verified: {app4.otp_verified}')
print(f'otp_verification_date: {app4.otp_verification_date}')
print(f'loan_approval: {app4.loan_approval}')
print(f'confirmation: {app4.confirmation}')
print(f'digital_signature_data: {app4.digital_signature_data if hasattr(app4, "digital_signature_data") else "N/A"}')

# Check bank details
print('\n=== Bank Details ===')
print(f'Bank Name: {app4.bank_name if hasattr(app4, "bank_name") else "N/A"}')
print(f'Account Number: {app4.account_number if hasattr(app4, "account_number") else "N/A"}')
print(f'Account Type: {app4.account_type if hasattr(app4, "account_type") else "N/A"}')
print(f'Branch Code: {app4.branch_code if hasattr(app4, "branch_code") else "N/A"}')

# Fix the acceptance issue
print('\n=== Fixing acceptance ===')
if app4.confirmation and not app4.agreement_accepted:
    print('Application confirmed but agreement_accepted is False. Fixing...')
    app4.agreement_accepted = True
    app4.acceptance_method = 'Electronic'
    app4.acceptance_date = app4.created_at
    app4.save()
    print('Fixed! agreement_accepted is now True')
else:
    print(f'No fix needed. confirmation={app4.confirmation}, agreement_accepted={app4.agreement_accepted}')
