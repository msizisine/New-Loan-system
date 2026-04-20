#!/usr/bin/env python
"""
Find loan application with identifier BCMCRAETZX
"""

import os
import sys
import django

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import LoanApplication
from apps.customers.models import Customer

def find_application():
    """Find application with identifier BCMCRAETZX"""
    print("🔍 SEARCHING FOR APPLICATION BCMCRAETZX")
    print("=" * 50)
    
    # Search by customer reference/ID
    customers = Customer.objects.all()
    print(f"Total customers: {customers.count()}")
    
    for customer in customers:
        print(f"Customer: {customer.full_name} - ID: {customer.id}")
        if hasattr(customer, 'reference_number'):
            print(f"  Reference: {customer.reference_number}")
        
        # Check customer's loan applications
        applications = customer.loan_applications.all()
        for app in applications:
            print(f"  Application {app.id}: {app.status}")
            if hasattr(app, 'reference_number'):
                print(f"    Reference: {app.reference_number}")
    
    # Search all applications for any reference field
    applications = LoanApplication.objects.all()
    print(f"\nTotal applications: {applications.count()}")
    
    for app in applications:
        print(f"App {app.id}: {app.customer.full_name} - {app.status}")
        # Check if application has any field that might contain BCMCRAETZX
        for field in app._meta.fields:
            field_name = field.name
            field_value = getattr(app, field_name)
            if field_value and 'BCMCRAETZX' in str(field_value):
                print(f"  🎯 FOUND IN {field_name}: {field_value}")
                return app
    
    print("❌ Application BCMCRAETZX not found")
    return None

if __name__ == "__main__":
    app = find_application()
    if app:
        print(f"\n✅ Found application: {app.id}")
    else:
        print(f"\n❌ Application not found")
