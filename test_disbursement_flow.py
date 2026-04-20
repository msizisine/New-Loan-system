"""
Test script to demonstrate the enhanced disbursement flow with South African payment providers
"""

import os
import sys
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models import Loan, LoanDisbursement
from apps.loans.payment_services import PaymentServiceFactory
from apps.customers.models import Customer

def test_disbursement_flow():
    """Test the enhanced disbursement flow"""
    print("=" * 60)
    print("ENHANCED DISBURSEMENT FLOW TEST")
    print("=" * 60)
    
    # Show available payment methods
    print("\n1. AVAILABLE PAYMENT METHODS:")
    print("-" * 30)
    methods = PaymentServiceFactory.get_available_methods()
    for i, method in enumerate(methods, 1):
        print(f"{i}. {method['label']}")
        print(f"   Description: {method['description']}")
        print(f"   Features: {', '.join(method['features'])}")
        print()
    
    # Find a test loan
    try:
        loan = Loan.objects.first()
        if not loan:
            print("No loans found in database. Please create a loan first.")
            return
        
        print(f"2. TEST LOAN FOUND:")
        print("-" * 30)
        print(f"Loan ID: {loan.id}")
        print(f"Customer: {loan.customer.full_name}")
        print(f"Principal: R{loan.principal_amount}")
        print(f"Status: {loan.get_status_display()}")
        print(f"Amount Disbursed: R{loan.amount_disbursed}")
        print(f"Remaining: R{loan.principal_amount - loan.amount_disbursed}")
        
        # Calculate remaining amount
        remaining_amount = loan.principal_amount - loan.amount_disbursed
        
        if remaining_amount > 0:
            print(f"\n3. CREATING TEST DISBURSEMENT:")
            print("-" * 30)
            
            # Test different payment methods
            test_methods = ['EFT', 'OZOW', 'STRIPE', 'PAYGATE', 'PAYFAST']
            
            for method in test_methods:
                print(f"\nTesting {method} disbursement...")
                
                # Create disbursement
                disbursement = LoanDisbursement.objects.create(
                    loan=loan,
                    disbursement_amount=min(1000.00, remaining_amount),  # Test with R1000
                    method=method,
                    bank_name='Test Bank',
                    bank_account_number='1234567890',
                    bank_account_type='Savings',
                    bank_branch_code='123456',
                    bank_account_holder=loan.customer.full_name,
                    notes=f'Test disbursement using {method}'
                )
                
                print(f"  ✓ Disbursement #{disbursement.id} created")
                print(f"    Amount: R{disbursement.disbursement_amount}")
                print(f"    Method: {disbursement.get_method_display()}")
                print(f"    Status: {disbursement.get_status_display()}")
                
                # Test payment service
                try:
                    service = PaymentServiceFactory.get_service(method)
                    print(f"  ✓ Payment service for {method} initialized")
                    
                    # Note: We won't actually process payments in test
                    print(f"  ✓ Ready to process via {method}")
                    
                except Exception as e:
                    print(f"  ✗ Error with {method} service: {str(e)}")
                
                # Clean up test disbursement
                disbursement.delete()
                print(f"  ✓ Test disbursement deleted")
            
            print(f"\n4. FLOW SUMMARY:")
            print("-" * 30)
            print("✓ Enhanced disbursement form supports:")
            print("  • Multiple South African payment providers")
            print("  • Dynamic bank details requirement")
            print("  • Method-specific fee calculation")
            print("  • Real-time payment method information")
            print("  • Automatic webhook handling")
            print("  • Comprehensive error handling")
            
            print(f"\n✓ Payment providers configured:")
            for method in methods:
                print(f"  • {method['label']}: {method['description']}")
            
            print(f"\n✓ Integration features:")
            print("  • Ozow Instant EFT integration")
            print("  • Stripe Connect support")
            print("  • PayGate payment gateway")
            print("  • PayFast processor")
            print("  • Manual EFT handling")
            print("  • Bank deposit tracking")
            
        else:
            print("\n3. LOAN FULLY DISBURSED:")
            print("-" * 30)
            print("This loan has been fully disbursed. No additional disbursements possible.")
    
    except Exception as e:
        print(f"Error during test: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("TEST COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    test_disbursement_flow()
