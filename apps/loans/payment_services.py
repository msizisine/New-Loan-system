"""
Payment integration services for loan disbursements.
Supports Ozow, manual EFT, and other payment methods for admin-initiated disbursements.
"""

import uuid
import hashlib
import requests
import urllib.parse
from decimal import Decimal
from datetime import datetime
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
from .models import LoanDisbursement


class PaymentProviderError(Exception):
    """Custom exception for payment provider errors"""
    pass


class OzowPaymentService:
    """
    Ozow payment integration service for admin-initiated EFT disbursements.
    Allows staff to process instant EFT payments to customers.
    """
    
    def __init__(self):
        self.site_id = getattr(settings, 'OZOW_SITE_ID', '')
        self.private_key = getattr(settings, 'OZOW_PRIVATE_KEY', '')
        self.api_key = getattr(settings, 'OZOW_API_KEY', '')
        self.is_test_mode = getattr(settings, 'OZOW_TEST_MODE', True)
        
        if self.is_test_mode:
            self.base_url = 'https://api.ozow.com/PostPaymentRequest'
        else:
            self.base_url = 'https://api.ozow.com/PostPaymentRequest'
    
    def initiate_disbursement(self, disbursement, return_url=None, notify_url=None):
        """
        Initiate an EFT disbursement via Ozow
        
        Args:
            disbursement: LoanDisbursement instance
            return_url: URL to redirect to after payment
            notify_url: Webhook URL for payment notifications
            
        Returns:
            dict: Payment initiation response
        """
        if not all([self.site_id, self.private_key, self.api_key]):
            raise PaymentProviderError("Ozow credentials not configured")
        
        # Generate unique transaction ID
        transaction_id = f"DISB-{disbursement.id}-{uuid.uuid4().hex[:8].upper()}"
        
        # Prepare payment data
        payment_data = {
            'SiteId': self.site_id,
            'IsTest': self.is_test_mode,
            'TransactionReference': transaction_id,
            'BankReference': f"LOAN-{disbursement.loan.id}",
            'Amount': str(disbursement.disbursement_amount),
            'Currency': 'ZAR',
            'CancelUrl': return_url or settings.BASE_URL + reverse('loans_staff:disbursement_detail', args=[disbursement.id]),
            'SuccessUrl': return_url or settings.BASE_URL + reverse('loans_staff:disbursement_detail', args=[disbursement.id]),
            'ErrorUrl': return_url or settings.BASE_URL + reverse('loans_staff:disbursement_detail', args=[disbursement.id]),
            'NotifyUrl': notify_url or settings.BASE_URL + reverse('loans_staff:ozow_webhook'),
            'TransactionId': transaction_id,
            'Optional1': str(disbursement.loan.customer.id),
            'Optional2': str(disbursement.loan.id),
            'Optional3': str(disbursement.id),
            'Optional4': 'DISBURSEMENT',
            'Optional5': disbursement.loan.customer.email,
        }
        
        # Add customer bank details for EFT
        if disbursement.method == 'OZOW':
            payment_data.update({
                'CustomerBankName': disbursement.bank_name,
                'CustomerAccountNumber': disbursement.bank_account_number,
                'CustomerAccountType': disbursement.bank_account_type,
                'CustomerBranchCode': disbursement.bank_branch_code,
                'CustomerAccountHolder': disbursement.bank_account_holder,
            })
        
        # Generate checksum
        payment_data['Checksum'] = self._generate_checksum(payment_data)
        
        try:
            # Make API request
            response = requests.post(self.base_url, json=payment_data, timeout=30)
            response.raise_for_status()
            
            response_data = response.json()
            
            # Update disbursement with payment details
            disbursement.payment_provider = 'OZOW'
            disbursement.payment_reference = transaction_id
            disbursement.payment_status_url = response_data.get('PaymentUrl', '')
            disbursement.payment_callback_data = response_data
            disbursement.status = 'PROCESSING'
            disbursement.save()
            
            return {
                'success': True,
                'payment_url': response_data.get('PaymentUrl'),
                'transaction_id': transaction_id,
                'message': 'Payment initiated successfully'
            }
            
        except requests.RequestException as e:
            raise PaymentProviderError(f"Ozow API error: {str(e)}")
        except Exception as e:
            raise PaymentProviderError(f"Payment initiation failed: {str(e)}")
    
    def _generate_checksum(self, data):
        """Generate Ozow checksum"""
        # Sort the data alphabetically by key
        sorted_data = sorted(data.items(), key=lambda x: x[0])
        
        # Create string to hash
        hash_string = ''
        for key, value in sorted_data:
            if key != 'Checksum' and value is not None:
                hash_string += str(value)
        
        # Append private key
        hash_string += self.private_key
        
        # Generate MD5 hash
        return hashlib.md5(hash_string.encode()).hexdigest()
    
    def verify_webhook(self, data):
        """Verify Ozow webhook authenticity"""
        received_checksum = data.get('Checksum')
        if not received_checksum:
            return False
        
        calculated_checksum = self._generate_checksum(data)
        return received_checksum == calculated_checksum
    
    def process_webhook(self, data):
        """Process Ozow webhook notification"""
        if not self.verify_webhook(data):
            raise PaymentProviderError("Invalid webhook signature")
        
        transaction_id = data.get('TransactionReference')
        status = data.get('TransactionStatus')
        amount = Decimal(data.get('Amount', '0'))
        
        try:
            disbursement = LoanDisbursement.objects.get(payment_reference=transaction_id)
            
            # Update webhook data
            disbursement.webhook_received = True
            disbursement.webhook_data = data
            
            if status == 'Complete' and amount == disbursement.disbursement_amount:
                # Payment successful
                disbursement.status = 'COMPLETED'
                disbursement.completed_at = timezone.now()
                disbursement.transaction_reference = data.get('TransactionId', transaction_id)
                
                # Update loan disbursed amount
                disbursement.loan.amount_disbursed += disbursement.disbursement_amount
                # Set loan to active when total amount (principal + initiation fee) is disbursed
                if disbursement.loan.amount_disbursed >= disbursement.loan.total_loan_amount:
                    disbursement.loan.status = 'ACTIVE'
                    disbursement.loan.disbursement_date = disbursement.completed_at
                    # Set first payment date (30 days from disbursement)
                    if not disbursement.loan.first_payment_date:
                        from datetime import timedelta
                        disbursement.loan.first_payment_date = (disbursement.completed_at + timedelta(days=30)).date()
                    # Set maturity date
                    if not disbursement.loan.maturity_date:
                        from datetime import timedelta
                        disbursement.loan.maturity_date = (disbursement.loan.first_payment_date + timedelta(days=disbursement.loan.term_months * 30))
                disbursement.loan.save()
                
            elif status in ['Failed', 'Cancelled', 'Expired']:
                # Payment failed
                disbursement.status = 'FAILED'
                disbursement.failure_reason = f"Payment {status}: {data.get('ErrorMessage', 'Unknown error')}"
            
            disbursement.save()
            
            return {
                'success': True,
                'disbursement_id': disbursement.id,
                'status': disbursement.status,
                'message': 'Webhook processed successfully'
            }
            
        except LoanDisbursement.DoesNotExist:
            raise PaymentProviderError(f"Disbursement not found for transaction: {transaction_id}")


class ManualEFTService:
    """
    Manual EFT payment service for traditional bank transfers.
    Allows staff to record and track manual EFT disbursements.
    """
    
    def __init__(self):
        pass
    
    def initiate_disbursement(self, disbursement, processed_by_user):
        """
        Initiate a manual EFT disbursement
        
        Args:
            disbursement: LoanDisbursement instance
            processed_by_user: User instance processing the disbursement
            
        Returns:
            dict: Disbursement initiation response
        """
        try:
            # Generate transaction reference
            transaction_ref = f"EFT-{disbursement.id}-{timezone.now().strftime('%Y%m%d%H%M%S')}"
            
            # Update disbursement
            disbursement.payment_provider = 'MANUAL_EFT'
            disbursement.payment_reference = transaction_ref
            disbursement.status = 'PROCESSING'
            disbursement.processed_by = processed_by_user
            disbursement.processed_at = timezone.now()
            disbursement.save()
            
            return {
                'success': True,
                'transaction_reference': transaction_ref,
                'message': 'Manual EFT disbursement initiated. Please complete the transfer manually.',
                'instructions': self._generate_payment_instructions(disbursement)
            }
            
        except Exception as e:
            raise PaymentProviderError(f"Manual EFT initiation failed: {str(e)}")
    
    def _generate_payment_instructions(self, disbursement):
        """Generate payment instructions for staff"""
        customer = disbursement.loan.customer
        
        instructions = [
            "MANUAL EFT PAYMENT INSTRUCTIONS",
            "================================",
            f"Amount: R{disbursement.disbursement_amount:,.2f}",
            f"Recipient: {disbursement.bank_account_holder}",
            f"Bank: {disbursement.bank_name}",
            f"Account Number: {disbursement.bank_account_number}",
            f"Account Type: {disbursement.bank_account_type}",
            f"Branch Code: {disbursement.bank_branch_code}",
            f"Reference: {disbursement.payment_reference}",
            "",
            "IMPORTANT:",
            "- Use the exact reference number above",
            "- Ensure recipient details match exactly",
            "- Upload proof of payment once completed",
            f"- Customer: {customer.full_name} ({customer.email})",
        ]
        
        return '\n'.join(instructions)
    
    def confirm_disbursement(self, disbursement, processed_by_user, notes="", proof_document=None):
        """
        Confirm completion of manual EFT disbursement
        
        Args:
            disbursement: LoanDisbursement instance
            processed_by_user: User instance confirming the disbursement
            notes: Optional notes about the disbursement
            proof_document: Optional proof document
            
        Returns:
            dict: Confirmation response
        """
        try:
            # Update disbursement
            disbursement.status = 'COMPLETED'
            disbursement.completed_at = timezone.now()
            disbursement.processed_by = processed_by_user
            disbursement.notes = f"Confirmed by {processed_by_user.get_full_name()}. {notes}"
            
            if proof_document:
                disbursement.proof_document = proof_document
            
            # Update loan disbursed amount
            disbursement.loan.amount_disbursed += disbursement.disbursement_amount
            
            # Create initiation fee charge when disbursement is completed
            if disbursement.loan.initiation_fee > 0:
                from .models_charges import MonthlyCharge
                from datetime import timedelta
                charge_date = disbursement.completed_at.date()
                period_start = charge_date.replace(day=1)
                period_end = (period_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                
                MonthlyCharge.objects.create(
                    loan=disbursement.loan,
                    charge_type='INITIATION_FEE',
                    charge_amount=disbursement.loan.initiation_fee,
                    charge_date=charge_date,
                    period_start=period_start,
                    period_end=period_end,
                    principal_balance=disbursement.loan.principal_amount,
                    days_in_period=30,
                    reference_number=f'IF-{disbursement.loan.id}-{charge_date.strftime("%Y%m")}',
                    applied_by=processed_by_user,
                    status='APPLIED'
                )
            
            # Set loan to active when disbursement is confirmed
            disbursement.loan.status = 'ACTIVE'
            disbursement.loan.disbursement_date = disbursement.completed_at
            # Set first payment date (30 days from disbursement)
            if not disbursement.loan.first_payment_date:
                from datetime import timedelta
                disbursement.loan.first_payment_date = (disbursement.completed_at + timedelta(days=30)).date()
            # Set maturity date
            if not disbursement.loan.maturity_date:
                from datetime import timedelta
                disbursement.loan.maturity_date = (disbursement.loan.first_payment_date + timedelta(days=disbursement.loan.term_months * 30))
            disbursement.loan.save()
            
            disbursement.save()
            
            return {
                'success': True,
                'message': 'Manual EFT disbursement confirmed successfully'
            }
            
        except Exception as e:
            raise PaymentProviderError(f"Manual EFT confirmation failed: {str(e)}")


class StripeConnectService:
    """
    Stripe Connect payment service for admin-initiated disbursements.
    Stripe operates in South Africa and supports payouts to South African bank accounts.
    """
    
    def __init__(self):
        self.secret_key = getattr(settings, 'STRIPE_SECRET_KEY', '')
        self.publishable_key = getattr(settings, 'STRIPE_PUBLISHABLE_KEY', '')
        self.is_test_mode = getattr(settings, 'STRIPE_TEST_MODE', True)
        
        import stripe
        stripe.api_key = self.secret_key
        self.stripe = stripe
    
    def initiate_disbursement(self, disbursement):
        """
        Initiate a disbursement via Stripe Connect
        
        Args:
            disbursement: LoanDisbursement instance
            
        Returns:
            dict: Disbursement initiation response
        """
        if not self.secret_key:
            raise PaymentProviderError("Stripe credentials not configured")
        
        try:
            # Create a transfer to the recipient's bank account
            # In production, you'd need to set up Stripe Connect accounts for recipients
            transfer = self.stripe.Transfers.create(
                amount=int(disbursement.disbursement_amount * 100),  # Convert to cents
                currency='zar',
                destination=self._get_or_create_recipient_account(disbursement),
                transfer_group=f"loan_disbursement_{disbursement.id}",
                metadata={
                    'disbursement_id': str(disbursement.id),
                    'loan_id': str(disbursement.loan.id),
                    'customer_id': str(disbursement.loan.customer.id),
                    'customer_email': disbursement.loan.customer.email
                }
            )
            
            # Update disbursement
            disbursement.payment_provider = 'STRIPE'
            disbursement.payment_reference = transfer.id
            disbursement.status = 'PROCESSING'
            disbursement.save()
            
            return {
                'success': True,
                'transfer_id': transfer.id,
                'message': 'Stripe transfer initiated successfully',
                'arrival_date': transfer.arrival_date
            }
            
        except Exception as e:
            raise PaymentProviderError(f"Stripe transfer failed: {str(e)}")
    
    def _get_or_create_recipient_account(self, disbursement):
        """Get or create Stripe recipient account for the customer"""
        # In a real implementation, you'd store Stripe customer/account IDs
        # For now, create a simple account using bank details
        try:
            account = self.stripe.Accounts.create(
                type='express',
                country='ZA',
                email=disbursement.loan.customer.email,
                capabilities={
                    'transfers': {'requested': True},
                },
                business_type='individual',
                individual={
                    'email': disbursement.loan.customer.email,
                }
            )
            
            # Add external bank account
            self.stripe.Accounts.create_external_account(
                account.id,
                external_account={
                    'object': 'bank_account',
                    'country': 'ZA',
                    'currency': 'zar',
                    'account_number': disbursement.bank_account_number,
                    'routing_number': disbursement.bank_branch_code,  # Branch code as routing number
                    'account_holder_name': disbursement.bank_account_holder,
                }
            )
            
            return account.id
            
        except Exception as e:
            raise PaymentProviderError(f"Failed to create recipient account: {str(e)}")


class PayGateService:
    """
    PayGate payment service for South African disbursements.
    PayGate is a leading South African payment gateway.
    """
    
    def __init__(self):
        self.merchant_id = getattr(settings, 'PAYGATE_MERCHANT_ID', '')
        self.secret_key = getattr(settings, 'PAYGATE_SECRET_KEY', '')
        self.is_test_mode = getattr(settings, 'PAYGATE_TEST_MODE', True)
        
        if self.is_test_mode:
            self.base_url = 'https://secure.paygate.co.za/payweb3/process.trans'
        else:
            self.base_url = 'https://secure.paygate.co.za/payweb3/process.trans'
    
    def initiate_disbursement(self, disbursement):
        """
        Initiate a disbursement via PayGate
        
        Args:
            disbursement: LoanDisbursement instance
            
        Returns:
            dict: Disbursement initiation response
        """
        if not all([self.merchant_id, self.secret_key]):
            raise PaymentProviderError("PayGate credentials not configured")
        
        try:
            # Generate unique transaction ID
            transaction_id = f"DISB-{disbursement.id}-{uuid.uuid4().hex[:8].upper()}"
            
            # Prepare payment data (PayGate primarily handles payments, not disbursements)
            # This would need to be adapted for PayGate's payout/transfer services
            payment_data = {
                'PAYGATE_ID': self.merchant_id,
                'REFERENCE': transaction_id,
                'AMOUNT': int(disbursement.disbursement_amount * 100),  # Convert to cents
                'CURRENCY': 'ZAR',
                'RETURN_URL': settings.BASE_URL + reverse('loans_staff:disbursement_detail', args=[disbursement.id]),
                'NOTIFY_URL': settings.BASE_URL + reverse('loans_staff:paygate_webhook'),
                'TRANSACTION_DATE': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            
            # Generate checksum
            payment_data['CHECKSUM'] = self._generate_checksum(payment_data)
            
            # Update disbursement
            disbursement.payment_provider = 'PAYGATE'
            disbursement.payment_reference = transaction_id
            disbursement.status = 'PROCESSING'
            disbursement.save()
            
            return {
                'success': True,
                'transaction_id': transaction_id,
                'message': 'PayGate disbursement initiated',
                'payment_url': self.base_url
            }
            
        except Exception as e:
            raise PaymentProviderError(f"PayGate disbursement failed: {str(e)}")
    
    def _generate_checksum(self, data):
        """Generate PayGate checksum"""
        # Sort the data alphabetically by key
        sorted_data = sorted(data.items(), key=lambda x: x[0])
        
        # Create string to hash
        hash_string = ''
        for key, value in sorted_data:
            if key != 'CHECKSUM' and value is not None:
                hash_string += str(value)
        
        # Append secret key
        hash_string += self.secret_key
        
        # Generate MD5 hash
        return hashlib.md5(hash_string.encode()).hexdigest()


class PayFastService:
    """
    PayFast payment service for South African disbursements.
    PayFast is a popular South African payment processor.
    """
    
    def __init__(self):
        self.merchant_id = getattr(settings, 'PAYFAST_MERCHANT_ID', '')
        self.merchant_key = getattr(settings, 'PAYFAST_MERCHANT_KEY', '')
        self.passphrase = getattr(settings, 'PAYFAST_PASSPHRASE', '')
        self.is_test_mode = getattr(settings, 'PAYFAST_TEST_MODE', True)
        
        if self.is_test_mode:
            self.base_url = 'https://sandbox.payfast.co.za/eng/process'
        else:
            self.base_url = 'https://www.payfast.co.za/eng/process'
    
    def initiate_disbursement(self, disbursement):
        """
        Initiate a disbursement via PayFast
        
        Args:
            disbursement: LoanDisbursement instance
            
        Returns:
            dict: Disbursement initiation response
        """
        if not all([self.merchant_id, self.merchant_key]):
            raise PaymentProviderError("PayFast credentials not configured")
        
        try:
            # Generate unique transaction ID
            transaction_id = f"DISB-{disbursement.id}-{uuid.uuid4().hex[:8].upper()}"
            
            # Prepare payment data
            payment_data = {
                'merchant_id': self.merchant_id,
                'merchant_key': self.merchant_key,
                'return_url': settings.BASE_URL + reverse('loans_staff:disbursement_detail', args=[disbursement.id]),
                'cancel_url': settings.BASE_URL + reverse('loans_staff:disbursement_detail', args=[disbursement.id]),
                'notify_url': settings.BASE_URL + reverse('loans_staff:payfast_webhook'),
                'm_payment_id': transaction_id,
                'amount': str(disbursement.disbursement_amount),
                'item_name': f'Loan Disbursement - {disbursement.loan.customer.full_name}',
                'item_description': f'Disbursement for Loan #{disbursement.loan.id}',
                'custom_int1': str(disbursement.id),
                'custom_int2': str(disbursement.loan.id),
                'custom_int3': str(disbursement.loan.customer.id),
                'custom_str1': disbursement.loan.customer.email,
                'email_confirmation': 1,
                'confirmation_address': disbursement.loan.customer.email,
            }
            
            # Generate signature
            payment_data['signature'] = self._generate_signature(payment_data)
            
            # Update disbursement
            disbursement.payment_provider = 'PAYFAST'
            disbursement.payment_reference = transaction_id
            disbursement.status = 'PROCESSING'
            disbursement.save()
            
            return {
                'success': True,
                'transaction_id': transaction_id,
                'message': 'PayFast disbursement initiated',
                'payment_url': f"{self.base_url}?{urllib.parse.urlencode(payment_data)}"
            }
            
        except Exception as e:
            raise PaymentProviderError(f"PayFast disbursement failed: {str(e)}")
    
    def _generate_signature(self, data):
        """Generate PayFast signature"""
        import urllib.parse
        
        # Sort the data alphabetically by key
        sorted_data = sorted(data.items(), key=lambda x: x[0])
        
        # Create string to hash
        hash_string = ''
        for key, value in sorted_data:
            if key != 'signature' and value is not None:
                hash_string += f"{key}={urllib.parse.quote_plus(str(value))}&"
        
        # Remove trailing & and append passphrase if available
        if hash_string.endswith('&'):
            hash_string = hash_string[:-1]
        
        if self.passphrase:
            hash_string += f"&passphrase={self.passphrase}"
        
        # Generate MD5 hash
        return hashlib.md5(hash_string.encode()).hexdigest()


class PaymentServiceFactory:
    """
    Factory class to create appropriate payment service instances
    """
    
    @staticmethod
    def get_service(method):
        """Get payment service instance based on method"""
        if method == 'OZOW':
            return OzowPaymentService()
        elif method == 'STRIPE':
            return StripeConnectService()
        elif method == 'PAYGATE':
            return PayGateService()
        elif method == 'PAYFAST':
            return PayFastService()
        elif method in ['EFT', 'BANK_DEPOSIT']:
            return ManualEFTService()
        else:
            raise PaymentProviderError(f"Unsupported payment method: {method}")
    
    @staticmethod
    def get_available_methods():
        """Get list of available payment methods for admin disbursements"""
        return [
            {
                'value': 'STRIPE',
                'label': 'Stripe Connect',
                'description': 'International payment processor with South African support',
                'features': ['Global reach', 'Advanced fraud protection', 'Multi-currency', 'Real-time tracking']
            },
            {
                'value': 'OZOW',
                'label': 'Ozow Instant EFT',
                'description': 'South African instant EFT payment platform',
                'features': ['Instant processing', 'All major SA banks', 'No card required', 'Real-time confirmation']
            },
            {
                'value': 'PAYGATE',
                'label': 'PayGate',
                'description': 'Leading South African payment gateway',
                'features': ['Local expertise', 'Multiple payment methods', 'Advanced security', '24/7 support']
            },
            {
                'value': 'PAYFAST',
                'label': 'PayFast',
                'description': 'Popular South African payment processor',
                'features': ['Easy integration', 'Low fees', 'Local support', 'Multiple payment options']
            },
            {
                'value': 'EFT',
                'label': 'Manual EFT',
                'description': 'Traditional electronic fund transfer',
                'features': ['Bank transfer', 'Manual processing', 'Proof of payment required']
            },
            {
                'value': 'BANK_DEPOSIT',
                'label': 'Bank Deposit',
                'description': 'Direct bank deposit at branch',
                'features': ['Branch deposit', 'Manual processing', 'Proof of deposit required']
            }
        ]
