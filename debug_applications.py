#!/usr/bin/env python
import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import LoanApplication
from apps.loans.models_extended import OnlineLoanApplication

print("=== Loan Application Debug ===")
total_apps = LoanApplication.objects.count()
print(f"Total LoanApplication objects: {total_apps}")

if total_apps > 0:
    print("\nRecent applications:")
    apps = LoanApplication.objects.all()[:10]
    for app in apps:
        print(f"ID: {app.id}")
        print(f"Status: {app.status}")
        print(f"Customer: {app.customer.full_name if app.customer else 'None'}")
        print(f"Created: {app.created_at}")
        print(f"---")
else:
    print("No LoanApplication objects found in database.")

print("\n=== Online Loan Application Debug ===")
total_online = OnlineLoanApplication.objects.count()
print(f"Total OnlineLoanApplication objects: {total_online}")

if total_online > 0:
    print("\nRecent online applications:")
    apps = OnlineLoanApplication.objects.all()[:10]
    for app in apps:
        print(f"ID: {app.id}")
        print(f"Status: {app.loan_approval}")
        print(f"Name: {app.first_name} {app.last_name}")
        print(f"Created: {app.created_at}")
        print(f"---")
else:
    print("No OnlineLoanApplication objects found in database.")

print("\n=== Applications by Status ===")
from django.db.models import Count
if total_apps > 0:
    status_counts = LoanApplication.objects.values('status').annotate(count=Count('id'))
    for item in status_counts:
        print(f"LoanApplication {item['status']}: {item['count']}")

if total_online > 0:
    status_counts = OnlineLoanApplication.objects.values('loan_approval').annotate(count=Count('id'))
    for item in status_counts:
        print(f"OnlineLoanApplication {item['loan_approval']}: {item['count']}")
