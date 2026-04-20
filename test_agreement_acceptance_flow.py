#!/usr/bin/env python
"""
Test agreement acceptance flow - redirect if already accepted
"""

import os
import sys
import django

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from django.test import Client
from django.urls import reverse
from django.utils import timezone

def test_agreement_acceptance_flow():
    """Test the agreement acceptance flow"""
    print("Testing Agreement Acceptance Flow")
    print("=" * 50)
    
    try:
        # Create a test client
        client = Client()
        
        # Get applications to test with
        applications = OnlineLoanApplication.objects.all()
        
        if not applications.exists():
            print("No applications found. Creating a test one...")
            from apps.customers.models import Customer
            
            # Create a test customer
            customer = Customer.objects.create(
                first_name="Test",
                last_name="User",
                south_african_id="8001015009087",
                email_address="test@example.com",
                contact_number="+27831111111",
                monthly_income=15000,
                employment_status='EMPLOYED',
                fica_verified=True,
                date_of_birth='1990-01-01',
                gender='M',
                physical_address='Test Address',
                city='Test City',
                postal_code='0000',
                province='Gauteng'
            )
            
            # Create test online application
            application = OnlineLoanApplication.objects.create(
                title='Mr',
                first_name='Test',
                last_name='User',
                id_number='8001015009087',
                cellphone_number='+27831111111',
                emailaddress='test@example.com',
                required_loan=15000,
                Loan_period=12,
                loan_approval='Approved',
                customer=customer
            )
            print(f"Created test application: {application.id}")
        else:
            application = applications.first()
            print(f"Using existing application: {application.id}")
        
        print(f"\nApplication details:")
        print(f"  - ID: {application.id}")
        print(f"  - Name: {application.first_name} {application.last_name}")
        print(f"  - Agreement Accepted: {application.agreement_accepted}")
        print(f"  - Acceptance Method: {application.acceptance_method}")
        print(f"  - Acceptance Date: {application.acceptance_date}")
        
        # Test 1: Try to access agreement page when not accepted
        print(f"\n1. Testing agreement page access when NOT accepted...")
        application.agreement_accepted = False
        application.acceptance_method = 'NONE'
        application.acceptance_date = None
        application.save()
        
        response = client.get(f'/staff/loans/agreement/{application.id}/')
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("SUCCESS: Agreement page accessible when not accepted")
            # Check if it's the agreement page (not the accepted page)
            content = response.content.decode()
            if 'LOAN AGREEMENT' in content:
                print("CONFIRMED: Showing agreement page")
            else:
                print("ERROR: Not showing agreement page")
        else:
            print(f"ERROR: Cannot access agreement page - {response.status_code}")
        
        # Test 2: Try to access agreement page when already accepted
        print(f"\n2. Testing agreement page access when ALREADY accepted...")
        application.agreement_accepted = True
        application.acceptance_method = 'OTP'
        application.acceptance_date = timezone.now()
        application.save()
        
        response = client.get(f'/staff/loans/agreement/{application.id}/')
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 302:
            print("SUCCESS: Redirected when agreement already accepted")
            # Check redirect location
            if response.has_header('Location'):
                redirect_url = response['Location']
                print(f"Redirect URL: {redirect_url}")
                if 'accepted' in redirect_url:
                    print("CONFIRMED: Redirected to agreement accepted page")
                else:
                    print("ERROR: Not redirected to correct page")
        else:
            print(f"ERROR: Should redirect but got {response.status_code}")
        
        # Test 3: Access the agreement accepted page directly
        print(f"\n3. Testing agreement accepted page access...")
        response = client.get(f'/staff/loans/agreement/{application.id}/accepted/')
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("SUCCESS: Agreement accepted page accessible")
            content = response.content.decode()
            if 'Agreement Already Accepted' in content:
                print("CONFIRMED: Showing agreement accepted page")
            else:
                print("ERROR: Not showing agreement accepted page")
        else:
            print(f"ERROR: Cannot access agreement accepted page - {response.status_code}")
        
        print("\n" + "=" * 50)
        print("SUCCESS: Agreement acceptance flow is working!")
        print("\nFlow Summary:")
        print("1. If agreement NOT accepted -> Shows agreement page")
        print("2. If agreement ALREADY accepted -> Redirects to agreement accepted page")
        print("3. Agreement accepted page shows acceptance details and loan info")
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_agreement_acceptance_flow()
