#!/usr/bin/env python
"""
Test OTP API endpoints
"""

import os
import sys
import django
import requests
import json

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

def test_otp_api():
    """Test OTP API endpoints"""
    print("OTP API Test")
    print("=" * 50)
    
    base_url = "http://localhost:8000"
    
    # Test data
    test_data = {
        "phone_number": "+27831111111",
        "application_id": 1
    }
    
    print(f"Testing OTP API at {base_url}")
    print(f"Test data: {test_data}")
    
    try:
        # Test send OTP endpoint
        print("\n1. Testing POST /otp/send/")
        response = requests.post(
            f"{base_url}/otp/send/",
            json=test_data,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Success: {data.get('success')}")
            print(f"Message: {data.get('message')}")
            print(f"SMS Sent: {data.get('sms_sent')}")
            print(f"WhatsApp Sent: {data.get('whatsapp_sent')}")
        else:
            print(f"Error: {response.status_code} - {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("Connection Error: Django server might not be running")
        print("Please run: python manage.py runserver")
        return False
    except Exception as e:
        print(f"Error: {str(e)}")
        return False
    
    return True

if __name__ == "__main__":
    test_otp_api()
