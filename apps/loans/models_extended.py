from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.utils import timezone
import random
import string


class BankStatement(models.Model):
    """Model for storing multiple bank statement files for a loan application"""
    application = models.ForeignKey('OnlineLoanApplication', on_delete=models.CASCADE, related_name='bank_statements')
    file = models.FileField(upload_to='documents/bank_statements/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Bank Statement"
        verbose_name_plural = "Bank Statements"
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"Bank Statement for Application {self.application.id} - {self.file.name}"


def create_new_acc_number():
    """Generate a unique account number"""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))

# Choice definitions
TITLE_CHOICES = [
    ('Mr', 'Mr'),
    ('Mrs', 'Mrs'),
    ('Miss', 'Miss'),
    ('Ms', 'Ms'),
    ('Dr', 'Dr'),
    ('Prof', 'Prof'),
]

NATIONALITY_CHOICES = [
    ('South African', 'South African'),
    ('Zimbabwean', 'Zimbabwean'),
    ('Mozambican', 'Mozambican'),
    ('Botswanan', 'Botswanan'),
    ('Namibian', 'Namibian'),
    ('Other', 'Other'),
]

GENDER_CHOICES = [
    ('Male', 'Male'),
    ('Female', 'Female'),
    ('Other', 'Other'),
]

RACE_CHOICES = [
    ('Black', 'Black'),
    ('White', 'White'),
    ('Coloured', 'Coloured'),
    ('Indian', 'Indian'),
    ('Asian', 'Asian'),
    ('Other', 'Other'),
]

PAYDAY_CHOICES = [
    ('1st', '1st of the month'),
    ('15th', '15th of the month'),
    ('25th', '25th of the month'),
    ('Last Day', 'Last day of the month'),
    ('Twice Monthly', 'Twice monthly'),
    ('Weekly', 'Weekly'),
]

APPROVAL_CHOICES = [
    ('Pending', 'Pending'),
    ('Approved', 'Approved'),
    ('Rejected', 'Rejected'),
    ('Under Review', 'Under Review'),
]

PERIOD_CHOICES = [
    (1, '1 Month'),
    (3, '3 Months'),
    (6, '6 Months'),
    (12, '12 Months'),
    (18, '18 Months'),
    (24, '24 Months'),
    (36, '36 Months'),
]

CHOICES = [
    ('Yes', 'Yes'),
    ('No', 'No'),
]


class OnlineLoanApplication(models.Model):
    """Comprehensive online loan application model"""
    
    # Personal Information
    title = models.CharField(max_length=10, choices=TITLE_CHOICES)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100)
    id_number = models.IntegerField(null=True, default=830112)
    nationality = models.CharField(max_length=100, blank=True, choices=NATIONALITY_CHOICES)
    gender = models.CharField(max_length=100, blank=True, choices=GENDER_CHOICES)
    race = models.CharField(max_length=100, blank=True, choices=RACE_CHOICES)
    
    # Address Information
    address_street = models.CharField(max_length=100, blank=True)
    address_town = models.CharField(max_length=100, blank=True)
    address_postcode = models.IntegerField()
    
    # Contact Information
    cellphone_number = models.CharField(
        max_length=15, 
        blank=True,
        validators=[RegexValidator(
            regex=r'^\+?27?\d{9,15}$',
            message='Enter a valid South African phone number.'
        )]
    )
    emailaddress = models.EmailField(blank=True)
    
    # Employment Information
    employer_name = models.CharField(max_length=100, blank=True)
    employee_number = models.CharField(max_length=100, blank=True)
    employer_contact = models.CharField(max_length=100, blank=False)
    pay_day = models.CharField(max_length=100, blank=True, choices=PAYDAY_CHOICES)
    
    # Financial Information
    gross_pay = models.IntegerField(
        default=0, 
        validators=[
            MinValueValidator(0, message="Value cannot be a negative number."), 
            MaxValueValidator(100000, message="Value cannot exceed the maximum allowed limit.")
        ]
    )
    net_pay = models.IntegerField(
        default=0, 
        validators=[
            MinValueValidator(0, message="Value cannot be a negative number."), 
            MaxValueValidator(100000, message="Value cannot exceed the maximum allowed limit.")
        ]
    )
    deductions = models.IntegerField(
        default=0, 
        validators=[
            MinValueValidator(0, message="Value cannot be a negative number."), 
            MaxValueValidator(100000, message="Value cannot exceed the maximum allowed limit.")
        ]
    )
    
    # Monthly Expenses
    expenses_loans = models.IntegerField(
        default=0, 
        validators=[
            MinValueValidator(0, message="Value cannot be a negative number."), 
            MaxValueValidator(100000, message="Value cannot exceed the maximum allowed limit.")
        ]
    )
    expense_transport = models.IntegerField(
        default=0, 
        validators=[
            MinValueValidator(0, message="Value cannot be a negative number."), 
            MaxValueValidator(100000, message="Value cannot exceed the maximum allowed limit.")
        ]
    )
    expense_groceries = models.IntegerField(
        default=0, 
        validators=[
            MinValueValidator(0, message="Value cannot be a negative number."), 
            MaxValueValidator(100000, message="Value cannot exceed the maximum allowed limit.")
        ]
    )
    expenses_cellphone = models.IntegerField(
        default=0, 
        validators=[
            MinValueValidator(0, message="Value cannot be a negative number."), 
            MaxValueValidator(100000, message="Value cannot exceed the maximum allowed limit.")
        ]
    )
    expense_other = models.IntegerField(
        default=0, 
        validators=[
            MinValueValidator(0, message="Value cannot be a negative number."), 
            MaxValueValidator(100000, message="Value cannot exceed the maximum allowed limit.")
        ]
    )
    
    # Loan Details
    required_loan = models.IntegerField(
        default=0, 
        validators=[
            MinValueValidator(0, message="Value cannot be a negative number."), 
            MaxValueValidator(100000, message="Value cannot exceed the maximum allowed limit.")
        ]
    )
    next_of_kin = models.CharField(max_length=100, blank=True)
    next_of_kinco = models.CharField(max_length=100, blank=True)
    loan_approval = models.CharField(default="Pending", max_length=100, choices=APPROVAL_CHOICES)
    Loan_period = models.IntegerField(choices=PERIOD_CHOICES, default=1)
    account_number = models.CharField(max_length=100, default=create_new_acc_number)
    purpose = models.TextField(blank=True, help_text="Purpose of the loan")
    
    # Bank Details (captured from loan agreement)
    bank_name = models.CharField(max_length=100, blank=True, verbose_name="Bank Name")
    bank_account_number = models.CharField(max_length=20, blank=True, verbose_name="Bank Account Number")
    bank_account_type = models.CharField(
        max_length=20,
        choices=[
            ('CHEQUE', 'Cheque Account'),
            ('SAVINGS', 'Savings Account'),
            ('TRANSMISSION', 'Transmission Account'),
        ],
        blank=True,
        verbose_name="Account Type"
    )
    bank_branch_code = models.CharField(max_length=6, blank=True, verbose_name="Branch Code")
    
    # FICA Documents
    support_doc = models.FileField(upload_to='uploads/', verbose_name="FICA - ID", null=True)
    support_doc1 = models.FileField(upload_to='uploads/', verbose_name="FICA - Proof of Res", null=True)
    support_doc2 = models.FileField(upload_to='uploads/', verbose_name="FICA - Recent Payslips", null=True)
    support_doc3 = models.FileField(upload_to='uploads/', verbose_name="FICA - 3 Months Bank Statements", null=True)
    
    # Verification and Compliance
    valid_doc = models.CharField(max_length=100, choices=CHOICES, default="No")
    affordability = models.CharField(max_length=100, choices=CHOICES, default="No")
    confirmation = models.BooleanField(default=False)
    
    # Metadata
    created_at = models.DateField(auto_now=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    class Meta:
        db_table = 'online_loan_applications'
        verbose_name = 'Online Loan Application'
        verbose_name_plural = 'Online Loan Applications'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} {self.first_name} {self.last_name} - {self.required_loan}"
    
    @property
    def full_name(self):
        return f"{self.title} {self.first_name} {self.last_name}"
    
    @property
    def total_expenses(self):
        """Calculate total monthly expenses"""
        return (
            self.expenses_loans + self.expense_transport + 
            self.expense_groceries + self.expenses_cellphone + 
            self.expense_other + self.deductions
        )
    
    @property
    def net_disposable_income(self):
        """Calculate net disposable income"""
        return self.net_pay - self.total_expenses
    
    @property
    def affordability_ratio(self):
        """Calculate loan affordability ratio"""
        if self.net_pay > 0:
            return (self.total_expenses / self.net_pay) * 100
        return 100
    
    def calculate_affordability_score(self):
        """Calculate affordability score based on NCR guidelines"""
        score = 100
        
        # Check if total expenses exceed 60% of net income (NCR guideline)
        if self.affordability_ratio > 60:
            score -= 30
        elif self.affordability_ratio > 40:
            score -= 15
        
        # Check if loan amount is reasonable compared to income
        if self.required_loan > self.net_pay * 3:
            score -= 20
        elif self.required_loan > self.net_pay * 2:
            score -= 10
        
        # Check if disposable income is positive
        if self.net_disposable_income <= 0:
            score -= 50
        
        return max(0, score)
    
    def is_affordable(self):
        """Check if loan is affordable according to NCR guidelines"""
        # Loan repayment should not exceed 30% of net income
        estimated_monthly_payment = self.required_loan / self.Loan_period
        if estimated_monthly_payment > (self.net_pay * 0.3):
            return False
        
        # Total expenses should not exceed 60% of net income
        if self.affordability_ratio > 60:
            return False
        
        # Must have positive disposable income
        if self.net_disposable_income <= 0:
            return False
        
        return True
    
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

    # Associated loan (created after disbursement)
    loan = models.ForeignKey(
        'Loan',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='online_application'
    )
