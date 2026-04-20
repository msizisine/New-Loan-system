#!/usr/bin/env python
"""
Test OTP verification API endpoint
"""

import requests
import json

def test_otp_verify():
    """Test OTP verification API endpoint"""
    print("Testing OTP Verification API")
    print("=" * 50)
    
    base_url = "http://localhost:8000"
    
    # Test data
    test_data = {
        "otp": "256901",  # Use the OTP from previous test
        "application_id": 1
    }
    
    try:
        print(f"Testing POST {base_url}/api/otp/verify/")
        print(f"Data: {test_data}")
        
        # Test verify OTP endpoint
        response = requests.post(
            f"{base_url}/api/otp/verify/",
            json=test_data,
            headers={'Content-Type': 'application/json'},
            timeout=5
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"Response JSON: {data}")
                print("SUCCESS: OTP verification is working!")
            except json.JSONDecodeError:
                print(f"Response HTML (first 500 chars): {response.text[:500]}")
                print("ERROR: API returned HTML instead of JSON")
        else:
            print(f"ERROR: HTTP {response.status_code}")
            print(f"Response: {response.text[:500]}")
            
    except requests.exceptions.ConnectionError:
        print("ERROR: Cannot connect to Django server")
    except requests.exceptions.Timeout:
        print("ERROR: Request timed out")
    except Exception as e:
        print(f"ERROR: {str(e)}")

if __name__ == "__main__":
    test_otp_verify()
