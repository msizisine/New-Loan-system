from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
import re
from datetime import datetime, date


class SouthAfricanIDValidator:
    def __call__(self, value):
        if not re.match(r'^\d{13}$', value):
            raise models.ValidationError('South African ID must be exactly 13 digits.')
        
        try:
            # Parse ID components
            yy = int(value[0:2])
            mm = int(value[2:4])
            dd = int(value[4:6])
            
            # Validate date
            current_year = datetime.now().year % 100
            century = 1900 if yy <= current_year else 2000
            birth_date = date(century + yy, mm, dd)
            
            # Validate citizenship (0=SA citizen, 1=permanent resident)
            citizenship = int(value[10])
            if citizenship not in [0, 1]:
                raise models.ValidationError('Invalid citizenship digit in ID.')
                
            # Validate checksum
            digits = [int(d) for d in value]
            checksum = sum(digits[i] * (13 - i) for i in range(12)) % 11
            if checksum != digits[12]:
                raise models.ValidationError('Invalid ID checksum.')
                
        except (ValueError, IndexError):
            raise models.ValidationError('Invalid South African ID format.')


class Customer(models.Model):
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
    ]
    
    EMPLOYMENT_STATUS_CHOICES = [
        ('EMPLOYED', 'Employed'),
        ('SELF_EMPLOYED', 'Self Employed'),
        ('UNEMPLOYED', 'Unemployed'),
        ('STUDENT', 'Student'),
        ('RETIRED', 'Retired'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile')
    
    # Personal Information
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    south_african_id = models.CharField(
        max_length=13,
        unique=True,
        validators=[RegexValidator(r'^\d{13}$', 'South African ID must be exactly 13 digits.')],
        help_text="13-digit South African ID number"
    )
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    date_of_birth = models.DateField()
    contact_number = models.CharField(
        max_length=15,
        validators=[RegexValidator(r'^\+?27?\d{9,15}$', 'Enter a valid South African phone number.')]
    )
    email_address = models.EmailField(unique=True)
    
    # Address Information
    physical_address = models.TextField()
    postal_address = models.TextField(blank=True)
    province = models.CharField(max_length=50)
    city = models.CharField(max_length=50)
    postal_code = models.CharField(
        max_length=4,
        validators=[RegexValidator(r'^\d{4}$', 'Postal code must be 4 digits.')]
    )
    
    # Employment Information
    employment_status = models.CharField(max_length=20, choices=EMPLOYMENT_STATUS_CHOICES)
    employer_name = models.CharField(max_length=200, blank=True)
    occupation = models.CharField(max_length=100, blank=True)
    monthly_income = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    employment_duration_months = models.PositiveIntegerField(null=True, blank=True)
    
    # Bank Information
    bank_name = models.CharField(max_length=100)
    bank_account_number = models.CharField(max_length=20)
    bank_account_type = models.CharField(
        max_length=20,
        choices=[
            ('CHEQUE', 'Cheque Account'),
            ('SAVINGS', 'Savings Account'),
            ('TRANSMISSION', 'Transmission Account'),
        ]
    )
    bank_branch_code = models.CharField(max_length=6)
    
    # Credit Information
    credit_score = models.PositiveIntegerField(null=True, blank=True)
    credit_bureau_reference = models.CharField(max_length=50, blank=True)
    
    # Compliance and Verification
    fica_verified = models.BooleanField(default=False)
    fica_verification_date = models.DateTimeField(null=True, blank=True)
    id_verified = models.BooleanField(default=False)
    id_verification_date = models.DateTimeField(null=True, blank=True)
    bank_account_verified = models.BooleanField(default=False)
    bank_verification_date = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'customers'
        verbose_name = 'Customer'
        verbose_name_plural = 'Customers'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.south_african_id})"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self):
        today = date.today()
        return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
    
    def calculate_affordability_score(self):
        """Calculate affordability score based on income and expenses"""
        if not self.monthly_income:
            return 0
        
        # Basic affordability calculation (can be enhanced)
        base_score = min(100, (self.monthly_income / 10000) * 100)
        
        # Employment stability bonus
        if self.employment_duration_months:
            if self.employment_duration_months >= 24:
                base_score += 20
            elif self.employment_duration_months >= 12:
                base_score += 10
            elif self.employment_duration_months >= 6:
                base_score += 5
        
        return min(100, base_score)


class FICADocument(models.Model):
    DOCUMENT_TYPES = [
        ('ID_COPY', 'ID Document Copy'),
        ('PROOF_ADDRESS', 'Proof of Address'),
        ('BANK_STATEMENT', 'Bank Statement'),
        ('PAYSLIP', 'Payslip'),
        ('UTILITY_BILL', 'Utility Bill'),
    ]
    
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='fica_documents')
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    document_file = models.FileField(upload_to='fica_documents/%Y/%m/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        db_table = 'fica_documents'
        verbose_name = 'FICA Document'
        verbose_name_plural = 'FICA Documents'
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.customer.full_name} - {self.get_document_type_display()}"


class CreditCheck(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='credit_checks')
    credit_bureau = models.CharField(max_length=50)  # TransUnion, Experian, etc.
    check_date = models.DateTimeField(auto_now_add=True)
    credit_score = models.PositiveIntegerField()
    total_debt = models.DecimalField(max_digits=12, decimal_places=2)
    monthly_debt_repayments = models.DecimalField(max_digits=12, decimal_places=2)
    payment_history_score = models.PositiveIntegerField(help_text="Score out of 100")
    adverse_records = models.TextField(blank=True)
    check_reference = models.CharField(max_length=50)
    
    class Meta:
        db_table = 'credit_checks'
        verbose_name = 'Credit Check'
        verbose_name_plural = 'Credit Checks'
        ordering = ['-check_date']
    
    def __str__(self):
        return f"{self.customer.full_name} - {self.credit_bureau} - {self.check_date.strftime('%Y-%m-%d')}"


class CustomerNote(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='notes')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_internal = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'customer_notes'
        verbose_name = 'Customer Note'
        verbose_name_plural = 'Customer Notes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.customer.full_name} - {self.created_at.strftime('%Y-%m-%d')}"
