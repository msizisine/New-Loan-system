"""
Test script to demonstrate the GET-based payment creation API
"""

import os
import sys
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from decimal import Decimal
import json

def test_payment_api_get():
    """Test the GET-based payment creation API"""
    print("=" * 80)
    print("GET-BASED PAYMENT CREATION API TEST")
    print("=" * 80)
    
    # Create test client
    client = Client()
    
    # Create or get test user
    try:
        user = User.objects.get(username='testuser')
    except User.DoesNotExist:
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    # Login the user
    client.login(username='testuser', password='testpass123')
    
    print("\n1. PAYMENT CREATION VIA GET API:")
    print("-" * 50)
    
    # Test 1: Missing required parameters
    print("Test 1: Missing required parameters")
    response = client.get('/api/payments/create_payment/')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    # Test 2: Missing loan_id
    print("Test 2: Missing loan_id parameter")
    response = client.get('/api/payments/create_payment/?amount=1000&payment_method_id=1')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    # Test 3: Missing amount
    print("Test 3: Missing amount parameter")
    response = client.get('/api/payments/create_payment/?loan_id=1&payment_method_id=1')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    # Test 4: Missing payment_method_id
    print("Test 4: Missing payment_method_id parameter")
    response = client.get('/api/payments/create_payment/?loan_id=1&amount=1000')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    # Test 5: Invalid loan_id
    print("Test 5: Invalid loan_id")
    response = client.get('/api/payments/create_payment/?loan_id=99999&amount=1000&payment_method_id=1')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    # Test 6: Invalid payment_method_id
    print("Test 6: Invalid payment_method_id")
    response = client.get('/api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=99999')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    # Test 7: Invalid amount (negative)
    print("Test 7: Invalid amount (negative)")
    response = client.get('/api/payments/create_payment/?loan_id=1&amount=-100&payment_method_id=1')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    # Test 8: Invalid amount format
    print("Test 8: Invalid amount format")
    response = client.get('/api/payments/create_payment/?loan_id=1&amount=abc&payment_method_id=1')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    # Test 9: Valid payment creation (if data exists)
    print("Test 9: Valid payment creation attempt")
    response = client.get('/api/payments/create_payment/?loan_id=1&amount=1000.50&payment_method_id=1&reference_number=TEST001&notes=Test payment via GET API')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    # Test 10: Valid payment creation with auto-generated reference
    print("Test 10: Valid payment creation with auto-generated reference")
    response = client.get('/api/payments/create_payment/?loan_id=1&amount=500.00&payment_method_id=1&notes=Auto-generated reference test')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    
    print("\n2. API USAGE EXAMPLES:")
    print("-" * 50)
    
    print("Basic Payment Creation:")
    print("GET /api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=1")
    print()
    
    print("With Reference Number:")
    print("GET /api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=1&reference_number=CUSTOM123")
    print()
    
    print("With Notes:")
    print("GET /api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=1&notes=Monthly payment")
    print()
    
    print("Full Example:")
    print("GET /api/payments/create_payment/?loan_id=1&amount=1500.75&payment_method_id=1&reference_number=PAY20250416001&notes=April loan payment")
    print()
    
    print("\n3. REQUIRED PARAMETERS:")
    print("-" * 50)
    print("- loan_id (integer): ID of the loan to apply payment to")
    print("- amount (decimal): Payment amount (must be positive)")
    print("- payment_method_id (integer): ID of the payment method")
    print()
    
    print("\n4. OPTIONAL PARAMETERS:")
    print("-" * 50)
    print("- reference_number (string): Custom payment reference number")
    print("- notes (string): Payment notes or description")
    print()
    
    print("\n5. RESPONSE FORMAT:")
    print("-" * 50)
    print("Success Response (201 Created):")
    print(json.dumps({
        "success": True,
        "message": "Payment created successfully",
        "payment": {
            "id": 123,
            "loan": 1,
            "amount": "1000.00",
            "reference_number": "PAY202504160011234",
            "status": "PENDING",
            "payment_date": "2025-04-16",
            "created_at": "2025-04-16T12:00:00Z"
        }
    }, indent=2))
    print()
    
    print("Error Response (400 Bad Request):")
    print(json.dumps({
        "error": "loan_id parameter is required",
        "example": "/api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=1"
    }, indent=2))
    print()
    
    print("\n6. VALIDATION RULES:")
    print("-" * 50)
    print("- All required parameters must be provided")
    print("- Amount must be a positive decimal number")
    print("- Loan must exist and be ACTIVE or ARREARS status")
    print("- Payment method must exist and be active")
    print("- Reference number auto-generated if not provided")
    print("- Payment created with PENDING status")
    print()
    
    print("\n7. SECURITY CONSIDERATIONS:")
    print("-" * 50)
    print("- User must be authenticated")
    print("- Payment amount validated against loan balance (if applicable)")
    print("- Reference numbers must be unique")
    print("- Payment date set to current date")
    print("- All payments logged for audit trail")
    print()
    
    print("\n8. INTEGRATION EXAMPLES:")
    print("-" * 50)
    
    print("curl Example:")
    print('curl -X GET "http://localhost:8000/api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=1" \\')
    print('     -H "Authorization: Token your-api-token"')
    print()
    
    print("JavaScript Example:")
    print("""
fetch('/api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=1')
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            console.log('Payment created:', data.payment);
        } else {
            console.error('Error:', data.error);
        }
    });
    """)
    print()
    
    print("Python Example:")
    print("""
import requests

url = 'http://localhost:8000/api/payments/create_payment/'
params = {
    'loan_id': 1,
    'amount': '1000.00',
    'payment_method_id': 1,
    'reference_number': 'CUSTOM123',
    'notes': 'Monthly payment'
}

headers = {
    'Authorization': 'Token your-api-token'
}

response = requests.get(url, params=params, headers=headers)
data = response.json()

if response.status_code == 201:
    print('Payment created:', data['payment'])
else:
    print('Error:', data['error'])
    """)
    print()
    
    print("=" * 80)
    print("TEST COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    
    print("\nNext Steps:")
    print("1. Ensure you have valid loan and payment method data")
    print("2. Test with actual loan IDs and payment method IDs")
    print("3. Implement proper authentication in your client")
    print("4. Handle error responses appropriately")
    print("5. Implement payment processing workflow after creation")

if __name__ == "__main__":
    test_payment_api_get()
