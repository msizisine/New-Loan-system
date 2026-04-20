#!/usr/bin/env python
"""
Test OTP through browser simulation
"""

import os
import sys
import django

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from django.test import Client
from apps.loans.models_extended import OnlineLoanApplication
import json

def test_otp_browser():
    """Test OTP through Django test client"""
    print("Testing OTP through Django Test Client")
    print("=" * 50)
    
    # Create test client
    client = Client()
    
    # Test data
    test_data = {
        "phone_number": "+27831111111",
        "application_id": 1
    }
    
    try:
        # Get application
        application = OnlineLoanApplication.objects.get(id=1)
        print(f"Found application: {application.id} - {application.first_name} {application.last_name}")
        
        # Test send_otp view
        print("\n1. Testing POST /otp/send/")
        response = client.post('/otp/send/', 
                              data=json.dumps(test_data),
                              content_type='application/json')
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.content.decode()}")
        
        if response.status_code == 200:
            response_data = json.loads(response.content.decode())
            print(f"Success: {response_data.get('success')}")
            print(f"Message: {response_data.get('message')}")
            print(f"SMS Sent: {response_data.get('sms_sent')}")
            print(f"WhatsApp Sent: {response_data.get('whatsapp_sent')}")
        else:
            print(f"Error: {response.status_code}")
        
        # Test verify_otp view
        print("\n2. Testing POST /otp/verify/")
        verify_data = {
            "otp": "123456",
            "application_id": 1
        }
        
        response = client.post('/otp/verify/',
                              data=json.dumps(verify_data),
                              content_type='application/json')
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.content.decode()}")
        
        if response.status_code == 200:
            response_data = json.loads(response.content.decode())
            print(f"Success: {response_data.get('success')}")
            print(f"Message: {response_data.get('message')}")
        
    except OnlineLoanApplication.DoesNotExist:
        print("Application with ID 1 not found")
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_otp_browser()
