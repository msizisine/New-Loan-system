from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
from datetime import date, timedelta
from apps.customers.models import Customer


class LoanProduct(models.Model):
    """Loan products with NCR compliant interest rates"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    minimum_amount = models.DecimalField(max_digits=12, decimal_places=2)
    maximum_amount = models.DecimalField(max_digits=12, decimal_places=2)
    minimum_term_months = models.PositiveIntegerField()
    maximum_term_months = models.PositiveIntegerField()
    
    # Interest rates (NCR compliant)
    interest_rate_type = models.CharField(
        max_length=20,
        choices=[
            ('FIXED', 'Fixed Rate'),
            ('VARIABLE', 'Variable Rate'),
        ],
        default='FIXED'
    )
    interest_rate = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Annual interest rate (%)"
    )
    
    # Fees (NCR compliant)
    initiation_fee = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="One-time initiation fee"
    )
    service_fee = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Monthly service fee"
    )
    
    # Requirements
    minimum_credit_score = models.PositiveIntegerField(default=0)
    minimum_income = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    fica_required = models.BooleanField(default=True)
    employment_required = models.BooleanField(default=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'loan_products'
        verbose_name = 'Loan Product'
        verbose_name_plural = 'Loan Products'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def calculate_monthly_payment(self, principal, term_months):
        """Calculate monthly payment using reducing balance method"""
        monthly_rate = Decimal(str(self.interest_rate)) / Decimal('100') / Decimal('12')
        
        if monthly_rate == 0:
            return principal / Decimal(str(term_months))
        
        # Reducing balance formula
        payment = principal * monthly_rate / (1 - (1 + monthly_rate) ** (-term_months))
        return payment.quantize(Decimal('0.01'))
    
    def calculate_total_repayment(self, principal, term_months):
        """Calculate total repayment amount"""
        monthly_payment = self.calculate_monthly_payment(principal, term_months)
        total_interest = (monthly_payment * term_months) - principal
        total_fees = self.initiation_fee + (self.service_fee * term_months)
        return principal + total_interest + total_fees


class LoanApplication(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('UNDER_REVIEW', 'Under Review'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('WITHDRAWN', 'Withdrawn'),
    ]
    
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='loan_applications')
    loan_product = models.ForeignKey(LoanProduct, on_delete=models.CASCADE)
    
    # Application details
    requested_amount = models.DecimalField(max_digits=12, decimal_places=2)
    requested_term_months = models.PositiveIntegerField()
    purpose = models.TextField(help_text="Purpose of the loan")
    
    # Automated assessment results
    credit_score_check = models.BooleanField(null=True, blank=True)
    affordability_check = models.BooleanField(null=True, blank=True)
    fica_check = models.BooleanField(null=True, blank=True)
    employment_check = models.BooleanField(null=True, blank=True)
    
    # Decision
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    approved_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    approved_term_months = models.PositiveIntegerField(null=True, blank=True)
    approved_interest_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Review process
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    review_date = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'loan_applications'
        verbose_name = 'Loan Application'
        verbose_name_plural = 'Loan Applications'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.customer.full_name} - {self.requested_amount} ({self.status})"
    
    def calculate_affordability(self):
        """Check if customer can afford the loan"""
        if not self.customer.monthly_income:
            return False, "No income information available"
        
        # Calculate monthly payment
        monthly_payment = self.loan_product.calculate_monthly_payment(
            self.requested_amount, self.requested_term_months
        )
        
        # Check affordability (payment should not exceed 30% of income)
        max_payment = self.customer.monthly_income * Decimal('0.3')
        
        if monthly_payment > max_payment:
            return False, f"Monthly payment ({monthly_payment}) exceeds 30% of income ({max_payment})"
        
        return True, "Affordable"
    
    def automated_assessment(self):
        """Perform automated assessment based on loan product requirements"""
        results = {}
        
        # Credit score check
        if self.loan_product.minimum_credit_score > 0:
            if self.customer.credit_score and self.customer.credit_score >= self.loan_product.minimum_credit_score:
                results['credit_score_check'] = True
            else:
                results['credit_score_check'] = False
        else:
            results['credit_score_check'] = True
        
        # Affordability check
        affordable, reason = self.calculate_affordability()
        results['affordability_check'] = affordable
        
        # FICA check
        if self.loan_product.fica_required:
            results['fica_check'] = self.customer.fica_verified
        else:
            results['fica_check'] = True
        
        # Employment check
        if self.loan_product.employment_required:
            results['employment_check'] = (
                self.customer.employment_status in ['EMPLOYED', 'SELF_EMPLOYED']
            )
        else:
            results['employment_check'] = True
        
        # Save results
        self.credit_score_check = results['credit_score_check']
        self.affordability_check = results['affordability_check']
        self.fica_check = results['fica_check']
        self.employment_check = results['employment_check']
        self.save()
        
        return results
    
    # Agreement acceptance tracking
    agreement_accepted = models.BooleanField(default=False)
    acceptance_method = models.CharField(
        max_length=20,
        choices=[
            ('SIGNATURE', 'Digital Signature'),
            ('OTP', 'OTP Verification'),
            ('NONE', 'Not Accepted')
        ],
        default='NONE'
    )
    acceptance_date = models.DateTimeField(null=True, blank=True)
    acceptance_ip_address = models.GenericIPAddressField(null=True, blank=True)
    digital_signature_data = models.TextField(blank=True, null=True, help_text="JSON data for digital signature")
    otp_verified = models.BooleanField(default=False)
    otp_verification_date = models.DateTimeField(null=True, blank=True)
    otp_phone_number = models.CharField(max_length=20, blank=True, null=True)


class Loan(models.Model):
    STATUS_CHOICES = [
        ('PENDING_DISBURSEMENT', 'Pending Disbursement'),
        ('ACTIVE', 'Active'),
        ('ARREARS', 'In Arrears'),
        ('COMPLETED', 'Completed'),
        ('DEFAULTED', 'Defaulted'),
        ('WRITTEN_OFF', 'Written Off'),
    ]
    
    loan_application = models.OneToOneField(LoanApplication, on_delete=models.CASCADE)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='loans')
    loan_product = models.ForeignKey(LoanProduct, on_delete=models.CASCADE)
    
    # Customer identification for registration
    south_african_id = models.CharField(max_length=13, null=True, blank=True, help_text="Customer's South African ID number for loan verification")
    
    # Loan details
    principal_amount = models.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    term_months = models.PositiveIntegerField()
    
    # Calculated amounts
    monthly_payment = models.DecimalField(max_digits=12, decimal_places=2)
    total_repayment = models.DecimalField(max_digits=12, decimal_places=2)
    initiation_fee = models.DecimalField(max_digits=10, decimal_places=2)
    monthly_service_fee = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Status and dates
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='PENDING_DISBURSEMENT')
    application_date = models.DateTimeField(auto_now_add=True)
    approval_date = models.DateTimeField(null=True, blank=True)
    disbursement_date = models.DateTimeField(null=True, blank=True)
    first_payment_date = models.DateField(null=True, blank=True)
    maturity_date = models.DateField(null=True, blank=True)
    
    # Amounts tracking
    amount_disbursed = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    balance_outstanding = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Arrears tracking
    days_in_arrears = models.PositiveIntegerField(default=0)
    last_payment_date = models.DateField(null=True, blank=True)
    
    # Staff
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_loans')
    disbursed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='disbursed_loans')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'loans'
        verbose_name = 'Loan'
        verbose_name_plural = 'Loans'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Loan #{self.id} - {self.customer.full_name} - {self.principal_amount}"
    
    def save(self, *args, **kwargs):
        if not self.monthly_payment:
            self.monthly_payment = self.loan_product.calculate_monthly_payment(
                self.principal_amount, self.term_months
            )
        
        if not self.total_repayment:
            self.total_repayment = self.loan_product.calculate_total_repayment(
                self.principal_amount, self.term_months
            )
        
        if not self.initiation_fee:
            self.initiation_fee = self.loan_product.initiation_fee
        
        if not self.monthly_service_fee:
            self.monthly_service_fee = self.loan_product.service_fee
        
        if not self.balance_outstanding:
            self.balance_outstanding = self.total_repayment
        
        super().save(*args, **kwargs)
    
    @property
    def total_loan_amount(self):
        """Total loan amount including principal and initiation fee"""
        return self.principal_amount + self.initiation_fee
    
    def calculate_arrears(self):
        """Calculate days in arrears"""
        if self.status not in ['ACTIVE', 'ARREARS']:
            return 0
        
        today = date.today()
        if self.last_payment_date:
            days_since_payment = (today - self.last_payment_date).days
            return max(0, days_since_payment - 30)  # 30 days grace period
        return 0
    
    def update_status(self):
        """Update loan status based on payment history"""
        self.days_in_arrears = self.calculate_arrears()
        
        if self.days_in_arrears > 0:
            self.status = 'ARREARS'
        elif self.balance_outstanding <= 0:
            self.status = 'COMPLETED'
        elif self.balance_outstanding > 0 and self.amount_disbursed > 0:
            self.status = 'ACTIVE'
        
        self.save()


class LoanDocument(models.Model):
    DOCUMENT_TYPES = [
        ('LOAN_AGREEMENT', 'Loan Agreement'),
        ('DISBURSEMENT_PROOF', 'Disbursement Proof'),
        ('PAYMENT_PROOF', 'Payment Proof'),
        ('IDENTITY', 'Identity Document'),
        ('INCOME_PROOF', 'Income Proof'),
        ('OTHER', 'Other Document'),
    ]
    
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    document_file = models.FileField(upload_to='loan_documents/%Y/%m/')
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    class Meta:
        db_table = 'loan_documents'
        verbose_name = 'Loan Document'
        verbose_name_plural = 'Loan Documents'
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.loan} - {self.get_document_type_display()}"


class LoanDisbursement(models.Model):
    """Model to track loan disbursements to borrowers"""
    
    DISBURSEMENT_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('CANCELLED', 'Cancelled'),
        ('REVERSED', 'Reversed'),
    ]
    
    DISBURSEMENT_METHOD_CHOICES = [
        ('EFT', 'Electronic Fund Transfer'),
        ('CASH', 'Cash Deposit'),
        ('CHEQUE', 'Cheque'),
        ('BANK_DEPOSIT', 'Bank Deposit'),
        ('OZOW', 'Ozow Instant EFT'),
        ('STRIPE', 'Stripe Connect'),
        ('PAYGATE', 'PayGate'),
        ('PAYFAST', 'PayFast'),
        ('YOCO', 'Yoco Payment'),
        ('PEACH_PAYMENTS', 'Peach Payments'),
        ('SILVERTAP', 'Silvertap EFT'),
    ]
    
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='loan_disbursements')
    
    # Disbursement details
    disbursement_amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=DISBURSEMENT_METHOD_CHOICES, default='EFT')
    status = models.CharField(max_length=20, choices=DISBURSEMENT_STATUS_CHOICES, default='PENDING')
    
    # Bank details for EFT
    bank_name = models.CharField(max_length=100, blank=True)
    bank_account_number = models.CharField(max_length=50, blank=True)
    bank_account_type = models.CharField(max_length=20, blank=True)
    bank_branch_code = models.CharField(max_length=10, blank=True)
    bank_account_holder = models.CharField(max_length=200, blank=True)
    
    # Processing details
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='loan_processed_disbursements')
    processed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Transaction details
    transaction_reference = models.CharField(max_length=100, blank=True)
    proof_document = models.FileField(upload_to='disbursement_proofs/%Y/%m/', null=True, blank=True)
    
    # Payment system integration fields
    payment_provider = models.CharField(max_length=50, blank=True, help_text="Payment provider (Ozow, Paystack, etc.)")
    payment_reference = models.CharField(max_length=100, blank=True, help_text="External payment reference")
    payment_status_url = models.URLField(blank=True, help_text="URL to check payment status")
    payment_callback_data = models.JSONField(default=dict, blank=True, help_text="Callback data from payment provider")
    webhook_received = models.BooleanField(default=False, help_text="Whether webhook was received")
    webhook_data = models.JSONField(default=dict, blank=True, help_text="Webhook payload data")
    
    # Notes and metadata
    notes = models.TextField(blank=True)
    failure_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'loan_disbursements'
        verbose_name = 'Loan Disbursement'
        verbose_name_plural = 'Loan Disbursements'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Disbursement #{self.id} - {self.loan} - R{self.disbursement_amount}"
    
    @property
    def customer_name(self):
        return self.loan.customer.full_name
    
    @property
    def loan_number(self):
        return f"LOAN-{self.loan.id:06d}"
    
    def calculate_fees(self):
        """Calculate disbursement fees"""
        # Example: R50 processing fee for EFT, R100 for other methods
        if self.method == 'EFT':
            return 50
        else:
            return 100
    
    @property
    def net_amount(self):
        """Net amount after fees"""
        return self.disbursement_amount - self.calculate_fees()
    
    def can_disburse(self):
        """Check if disbursement can be processed"""
        if self.loan.status != 'ACTIVE':
            return False, "Loan must be active before disbursement"
        
        if self.disbursement_amount > self.loan.amount_disbursed + self.disbursement_amount:
            return False, "Disbursement amount exceeds loan limit"
        
        return True, "Disbursement can be processed"
    
    def process_disbursement(self, user=None):
        """Process the disbursement using appropriate payment service"""
        from .payment_services import PaymentServiceFactory, PaymentProviderError
        
        can_process, message = self.can_disburse()
        if not can_process:
            self.status = 'FAILED'
            self.failure_reason = message
            self.save()
            return False, message
        
        try:
            # Get appropriate payment service
            payment_service = PaymentServiceFactory.get_service(self.method)
            
            # Process disbursement based on method
            if self.method in ['OZOW', 'STRIPE', 'PAYGATE', 'PAYFAST']:
                # For online payment providers, initiate payment and return details
                result = payment_service.initiate_disbursement(self)
                if self.method == 'STRIPE':
                    return True, f"Stripe transfer initiated: {result.get('transfer_id', 'No ID')}"
                else:
                    return True, f"{self.method} payment initiated: {result.get('payment_url', 'No URL')}"
                
            elif self.method in ['EFT', 'BANK_DEPOSIT']:
                # For manual EFT, generate instructions
                result = payment_service.initiate_disbursement(self, user)
                return True, f"Manual {self.method} initiated: {result.get('message', '')}"
                
            else:
                # Fallback to original simulation for other methods
                self.status = 'PROCESSING'
                self.processed_by = user
                self.processed_at = timezone.now()
                self.save()
                
                # Generate transaction reference
                import uuid
                self.transaction_reference = f"DISB-{uuid.uuid4().hex[:8].upper()}"
                
                # Simulate processing delay
                import time
                time.sleep(1)
                
                # Mark as completed
                self.status = 'COMPLETED'
                self.completed_at = timezone.now()
                
                # Update loan disbursed amount
                self.loan.amount_disbursed += self.disbursement_amount
                
                # Create initiation fee charge when disbursement is completed
                if self.loan.initiation_fee > 0:
                    from .models_charges import MonthlyCharge
                    from datetime import timedelta
                    charge_date = self.completed_at.date()
                    period_start = charge_date.replace(day=1)
                    period_end = (period_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                    
                    MonthlyCharge.objects.create(
                        loan=self.loan,
                        charge_type='INITIATION_FEE',
                        charge_amount=self.loan.initiation_fee,
                        charge_date=charge_date,
                        period_start=period_start,
                        period_end=period_end,
                        principal_balance=self.loan.principal_amount,
                        days_in_period=30,
                        reference_number=f'IF-{self.loan.id}-{charge_date.strftime("%Y%m")}',
                        applied_by=user,
                        status='APPLIED'
                    )
                
                # Set loan to active when total amount (principal + initiation fee) is disbursed
                if self.loan.amount_disbursed >= self.loan.total_loan_amount:
                    self.loan.status = 'ACTIVE'
                    self.loan.disbursement_date = self.completed_at
                    # Set first payment date (30 days from disbursement)
                    if not self.loan.first_payment_date:
                        from datetime import timedelta
                        self.loan.first_payment_date = (self.completed_at + timedelta(days=30)).date()
                    # Set maturity date
                    if not self.loan.maturity_date:
                        from datetime import timedelta
                        self.loan.maturity_date = (self.loan.first_payment_date + timedelta(days=self.loan.term_months * 30))
                self.loan.save()
                
                self.save()
                return True, "Disbursement completed successfully"
                
        except PaymentProviderError as e:
            self.status = 'FAILED'
            self.failure_reason = str(e)
            self.save()
            return False, f"Payment provider error: {str(e)}"
        except Exception as e:
            self.status = 'FAILED'
            self.failure_reason = str(e)
            self.save()
            return False, f"Disbursement failed: {str(e)}"
