from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
from apps.loans.models import Loan
import json
import base64
from cryptography.fernet import Fernet


class PaymentMethod(models.Model):
    """Payment methods available in South Africa"""
    METHOD_TYPES = [
        ('EFT', 'Electronic Funds Transfer'),
        ('DEBIT_ORDER', 'Debit Order'),
        ('CASH_DEPOSIT', 'Cash Deposit'),
        ('CREDIT_CARD', 'Credit Card'),
        ('PAYPAL', 'PayPal'),
        ('OZOW', 'Ozow (Instant EFT)'),
        ('PAYFAST', 'PayFast'),
        ('YOCO', 'Yoco'),
    ]
    
    name = models.CharField(max_length=100)
    method_type = models.CharField(max_length=20, choices=METHOD_TYPES)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    processing_fee_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="Processing fee percentage"
    )
    processing_fee_fixed = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text="Fixed processing fee"
    )
    
    class Meta:
        db_table = 'payment_methods'
        verbose_name = 'Payment Method'
        verbose_name_plural = 'Payment Methods'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def calculate_processing_fee(self, amount):
        """Calculate processing fee for a given amount"""
        percentage_fee = (amount * self.processing_fee_percentage) / Decimal('100')
        return percentage_fee + self.processing_fee_fixed


class Disbursement(models.Model):
    """Loan disbursement records"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='disbursements')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE)
    
    # Bank details for disbursement
    bank_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=20)
    account_holder = models.CharField(max_length=200)
    branch_code = models.CharField(max_length=6)
    
    # Status and tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    reference_number = models.CharField(max_length=50, unique=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    
    # Processing details
    processing_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Dates
    requested_date = models.DateTimeField(auto_now_add=True)
    processed_date = models.DateTimeField(null=True, blank=True)
    completed_date = models.DateTimeField(null=True, blank=True)
    
    # Staff
    processed_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='processed_disbursements')
    
    # Notes
    notes = models.TextField(blank=True)
    failure_reason = models.TextField(blank=True)
    
    class Meta:
        db_table = 'disbursements'
        verbose_name = 'Disbursement'
        verbose_name_plural = 'Disbursements'
        ordering = ['-requested_date']
    
    def __str__(self):
        return f"Disbursement {self.reference_number} - {self.loan}"
    
    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = f"DISB{date.today().strftime('%Y%m%d')}{self.id:06d}"
        
        if not self.net_amount:
            self.processing_fee = self.payment_method.calculate_processing_fee(self.amount)
            self.net_amount = self.amount - self.processing_fee
        
        super().save(*args, **kwargs)
    
    def complete_disbursement(self):
        """Mark disbursement as completed and update loan"""
        self.status = 'COMPLETED'
        self.completed_date = timezone.now()
        self.save()
        
        # Update loan
        loan = self.loan
        loan.amount_disbursed += self.net_amount
        loan.disbursement_date = self.completed_date
        
        # Set first payment date (30 days from disbursement)
        if not loan.first_payment_date:
            loan.first_payment_date = (self.completed_date + timedelta(days=30)).date()
        
        # Set maturity date
        if not loan.maturity_date:
            loan.maturity_date = (loan.first_payment_date + timedelta(days=loan.term_months * 30))
        
        loan.update_status()


class PaymentSchedule(models.Model):
    """Scheduled payments for loans"""
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='payment_schedules')
    
    # Payment details
    installment_number = models.PositiveIntegerField()
    due_date = models.DateField()
    amount_due = models.DecimalField(max_digits=12, decimal_places=2)
    principal_amount = models.DecimalField(max_digits=12, decimal_places=2)
    interest_amount = models.DecimalField(max_digits=12, decimal_places=2)
    service_fee = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Status
    is_paid = models.BooleanField(default=False)
    paid_date = models.DateField(null=True, blank=True)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    # Late payment tracking
    days_late = models.PositiveIntegerField(default=0)
    late_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'payment_schedules'
        verbose_name = 'Payment Schedule'
        verbose_name_plural = 'Payment Schedules'
        unique_together = ['loan', 'installment_number']
        ordering = ['loan', 'installment_number']
    
    def __str__(self):
        return f"Installment {self.installment_number} - {self.loan} - {self.due_date}"
    
    def calculate_days_late(self):
        """Calculate days past due"""
        if self.is_paid:
            return 0
        
        today = date.today()
        if self.due_date < today:
            return (today - self.due_date).days
        return 0
    
    def calculate_late_fee(self):
        """Calculate late fee (5% of installment amount per month late)"""
        if self.days_late > 0:
            monthly_late_rate = Decimal('0.05')  # 5% per month
            months_late = Decimal(str(self.days_late)) / Decimal('30')
            return (self.amount_due * monthly_late_rate * months_late).quantize(Decimal('0.01'))
        return Decimal('0')
    
    def update_status(self):
        """Update payment status and calculate fees"""
        self.days_late = self.calculate_days_late()
        self.late_fee = self.calculate_late_fee()
        self.save()


class Payment(models.Model):
    """Actual payments received"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('REFUNDED', 'Refunded'),
    ]
    
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='payments')
    payment_schedule = models.ForeignKey(
        PaymentSchedule, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='payments'
    )
    
    # Payment details
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE)
    
    # Status and tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    reference_number = models.CharField(max_length=50, unique=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    
    # Processing details
    processing_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Dates
    payment_date = models.DateTimeField(default=timezone.now)
    processed_date = models.DateTimeField(null=True, blank=True)
    
    # Payer information
    payer_name = models.CharField(max_length=200, blank=True)
    payer_reference = models.CharField(max_length=100, blank=True)
    
    # Staff
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Notes
    notes = models.TextField(blank=True)
    failure_reason = models.TextField(blank=True)
    
    class Meta:
        db_table = 'payments'
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'
        ordering = ['-payment_date']
    
    def __str__(self):
        return f"Payment {self.reference_number} - {self.loan} - {self.amount}"
    
    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = f"PAY{date.today().strftime('%Y%m%d')}{self.id:06d}"
        
        if not self.net_amount:
            self.processing_fee = self.payment_method.calculate_processing_fee(self.amount)
            self.net_amount = self.amount - self.processing_fee
        
        super().save(*args, **kwargs)
    
    def apply_payment(self):
        """Apply payment to loan and update schedules"""
        if self.status != 'COMPLETED':
            return
        
        loan = self.loan
        remaining_amount = self.net_amount
        
        # Find outstanding payment schedules
        outstanding_schedules = PaymentSchedule.objects.filter(
            loan=loan, is_paid=False
        ).order_by('installment_number')
        
        for schedule in outstanding_schedules:
            if remaining_amount <= 0:
                break
            
            # Calculate amount due including late fees
            total_due = schedule.amount_due + schedule.late_fee
            
            if remaining_amount >= total_due:
                # Full payment
                schedule.is_paid = True
                schedule.paid_date = self.payment_date.date()
                schedule.paid_amount = total_due
                schedule.save()
                remaining_amount -= total_due
            else:
                # Partial payment - apply to principal first
                schedule.paid_amount = remaining_amount
                # Note: In a real system, you'd need more sophisticated partial payment logic
                remaining_amount = 0
        
        # Update loan totals
        loan.total_paid += self.net_amount
        loan.balance_outstanding = max(0, loan.balance_outstanding - self.net_amount)
        loan.last_payment_date = self.payment_date.date()
        loan.update_status()
        loan.save()


class Refund(models.Model):
    """Refund records for overpayments or errors"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='refunds')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.TextField()
    
    # Status and tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    reference_number = models.CharField(max_length=50, unique=True)
    
    # Refund details
    refund_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE)
    bank_details = models.TextField(blank=True)
    
    # Dates
    requested_date = models.DateTimeField(auto_now_add=True)
    processed_date = models.DateTimeField(null=True, blank=True)
    
    # Staff
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='refund_requests')
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        db_table = 'refunds'
        verbose_name = 'Refund'
        verbose_name_plural = 'Refunds'
        ordering = ['-requested_date']
    
    def __str__(self):
        return f"Refund {self.reference_number} - {self.payment}"
    
    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = f"REF{date.today().strftime('%Y%m%d')}{self.id:06d}"
        super().save(*args, **kwargs)


class RepaymentSource(models.Model):
    """API connectors and repayment sources"""
    SOURCE_TYPES = [
        ('MANUAL', 'Manual Entry'),
        ('CSV_UPLOAD', 'CSV Upload'),
        ('API_CONNECTOR', 'API Connector'),
    ]
    
    name = models.CharField(max_length=100)
    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    
    # API Configuration (encrypted)
    api_endpoint = models.URLField(blank=True, help_text="API endpoint URL")
    api_credentials = models.TextField(
        blank=True, 
        help_text="Encrypted API credentials (JSON format)"
    )
    api_headers = models.TextField(
        blank=True,
        help_text="Custom API headers (JSON format)"
    )
    api_mapping = models.TextField(
        blank=True,
        help_text="Field mapping for API (JSON format)"
    )
    
    # Configuration
    auto_sync = models.BooleanField(default=False, help_text="Automatically sync repayments")
    sync_frequency = models.CharField(
        max_length=20,
        choices=[
            ('HOURLY', 'Hourly'),
            ('DAILY', 'Daily'),
            ('WEEKLY', 'Weekly'),
            ('MONTHLY', 'Monthly'),
        ],
        default='DAILY'
    )
    last_sync = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'repayment_sources'
        verbose_name = 'Repayment Source'
        verbose_name_plural = 'Repayment Sources'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_source_type_display()})"
    
    def encrypt_credentials(self, credentials_dict):
        """Encrypt API credentials"""
        try:
            key = Fernet.generate_key()
            fernet = Fernet(key)
            encrypted_data = fernet.encrypt(json.dumps(credentials_dict).encode())
            return base64.b64encode(encrypted_data).decode()
        except Exception:
            return ""
    
    def decrypt_credentials(self):
        """Decrypt API credentials"""
        try:
            encrypted_data = base64.b64decode(self.api_credentials.encode())
            # Note: In production, store the key securely
            key = b'your-encryption-key-here'  # Replace with secure key management
            fernet = Fernet(key)
            return json.loads(fernet.decrypt(encrypted_data).decode())
        except Exception:
            return {}
    
    def set_credentials(self, credentials_dict):
        """Set and encrypt API credentials"""
        self.api_credentials = self.encrypt_credentials(credentials_dict)
        self.save()
    
    def get_credentials(self):
        """Get and decrypt API credentials"""
        return self.decrypt_credentials()


class RepaymentBatch(models.Model):
    """Batch processing for CSV uploads and API syncs"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('PARTIAL', 'Partial Success'),
    ]
    
    source = models.ForeignKey(RepaymentSource, on_delete=models.CASCADE, related_name='batches')
    batch_reference = models.CharField(max_length=50, unique=True)
    
    # Processing details
    total_records = models.PositiveIntegerField(default=0)
    processed_records = models.PositiveIntegerField(default=0)
    failed_records = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    # File attachment for CSV uploads
    csv_file = models.FileField(
        upload_to='repayment_batches/%Y/%m/', 
        null=True, 
        blank=True
    )
    
    # Results
    success_details = models.JSONField(default=dict, blank=True)
    error_details = models.JSONField(default=dict, blank=True)
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Staff
    processed_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='repayment_batches'
    )
    
    class Meta:
        db_table = 'repayment_batches'
        verbose_name = 'Repayment Batch'
        verbose_name_plural = 'Repayment Batches'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Batch {self.batch_reference} - {self.get_status_display()}"
    
    def save(self, *args, **kwargs):
        if not self.batch_reference:
            self.batch_reference = f"RB{timezone.now().strftime('%Y%m%d%H%M%S')}"
        super().save(*args, **kwargs)
    
    @property
    def success_rate(self):
        """Calculate success rate"""
        if self.total_records == 0:
            return 0
        return (self.processed_records / self.total_records) * 100


class RepaymentImport(models.Model):
    """Individual repayment records from imports"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSED', 'Processed'),
        ('FAILED', 'Failed'),
        ('SKIPPED', 'Skipped'),
    ]
    
    batch = models.ForeignKey(RepaymentBatch, on_delete=models.CASCADE, related_name='imports')
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='repayment_imports')
    
    # Payment details from import
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_date = models.DateTimeField()
    reference_number = models.CharField(max_length=100, blank=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    
    # Payer information
    payer_name = models.CharField(max_length=200, blank=True)
    payer_reference = models.CharField(max_length=100, blank=True)
    payment_method = models.CharField(max_length=50, blank=True)
    
    # Processing status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    error_message = models.TextField(blank=True)
    
    # Matched payment (if successfully processed)
    payment = models.ForeignKey(
        'Payment', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='import_records'
    )
    
    # Row number for CSV imports
    row_number = models.PositiveIntegerField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'repayment_imports'
        verbose_name = 'Repayment Import'
        verbose_name_plural = 'Repayment Imports'
        ordering = ['batch', 'row_number']
        unique_together = ['batch', 'reference_number']
    
    def __str__(self):
        return f"Import {self.id} - {self.reference_number} ({self.get_status_display()})"


class APIConnectorLog(models.Model):
    """Log of API connector activities"""
    ACTION_TYPES = [
        ('SYNC', 'Sync Repayments'),
        ('TEST', 'Test Connection'),
        ('WEBHOOK', 'Webhook Received'),
        ('ERROR', 'Error Occurred'),
    ]
    
    source = models.ForeignKey(RepaymentSource, on_delete=models.CASCADE, related_name='logs')
    action_type = models.CharField(max_length=20, choices=ACTION_TYPES)
    
    # Request/Response details
    request_data = models.JSONField(default=dict, blank=True)
    response_data = models.JSONField(default=dict, blank=True)
    status_code = models.IntegerField(null=True, blank=True)
    
    # Results
    success = models.BooleanField(default=False)
    repayments_found = models.PositiveIntegerField(default=0)
    repayments_processed = models.PositiveIntegerField(default=0)
    
    # Error details
    error_message = models.TextField(blank=True)
    error_details = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'api_connector_logs'
        verbose_name = 'API Connector Log'
        verbose_name_plural = 'API Connector Logs'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.source.name} - {self.get_action_type_display()} - {self.created_at}"


