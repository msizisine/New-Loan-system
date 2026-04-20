"""
Models for monthly charges (interest, service fees, insurance)
"""

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone
from django.db.models import Sum, Q
from .models import Loan


class MonthlyCharge(models.Model):
    """Individual monthly charge records"""
    
    CHARGE_TYPES = [
        ('INTEREST', 'Monthly Interest'),
        ('SERVICE_FEE', 'Monthly Service Fee'),
        ('INSURANCE', 'Insurance Premium'),
        ('INITIATION_FEE', 'Initiation Fee'),
        ('LATE_FEE', 'Late Payment Fee'),
        ('PENALTY', 'Penalty Fee'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPLIED', 'Applied'),
        ('WAIVED', 'Waived'),
        ('FAILED', 'Failed'),
    ]
    
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='monthly_charges')
    charge_type = models.CharField(max_length=20, choices=CHARGE_TYPES)
    
    # Charge details
    charge_amount = models.DecimalField(max_digits=12, decimal_places=2)
    charge_date = models.DateField()
    period_start = models.DateField()
    period_end = models.DateField()
    
    # Calculation details
    principal_balance = models.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    days_in_period = models.PositiveIntegerField(default=30)
    
    # Status and tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    applied_date = models.DateTimeField(null=True, blank=True)
    reference_number = models.CharField(max_length=50, unique=True)
    
    # Staff
    applied_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='applied_charges'
    )
    
    # Notes and reasons
    notes = models.TextField(blank=True)
    waiver_reason = models.TextField(blank=True)
    failure_reason = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'monthly_charges'
        verbose_name = 'Monthly Charge'
        verbose_name_plural = 'Monthly Charges'
        ordering = ['-charge_date', 'loan']
        unique_together = ['loan', 'charge_type', 'charge_date']
        indexes = [
            models.Index(fields=['loan', 'charge_date']),
            models.Index(fields=['charge_type', 'status']),
            models.Index(fields=['charge_date']),
        ]
    
    def __str__(self):
        return f"{self.get_charge_type_display()} - {self.loan} - {self.charge_date}"
    
    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = f"CHG{self.charge_date.strftime('%Y%m%d')}{self.loan.id:06d}"
        super().save(*args, **kwargs)
    
    def apply_charge(self, applied_by_user=None):
        """Apply the charge to the loan balance"""
        if self.status != 'PENDING':
            raise ValueError("Charge must be in PENDING status to be applied")
        
        with transaction.atomic():
            # Update loan balance
            self.loan.balance_outstanding += self.charge_amount
            self.loan.save()
            
            # Update charge status
            self.status = 'APPLIED'
            self.applied_date = timezone.now()
            self.applied_by = applied_by_user
            self.save()
            
            # Create charge application record
            ChargeApplication.objects.create(
                charge=self,
                previous_balance=self.loan.balance_outstanding - self.charge_amount,
                new_balance=self.loan.balance_outstanding,
                applied_by=applied_by_user
            )
    
    def waive_charge(self, reason, waived_by_user=None):
        """Waive the charge"""
        if self.status != 'PENDING':
            raise ValueError("Charge must be in PENDING status to be waived")
        
        self.status = 'WAIVED'
        self.waiver_reason = reason
        self.applied_by = waived_by_user
        self.applied_date = timezone.now()
        self.save()
    
    @classmethod
    def calculate_interest_charge(cls, loan, charge_date):
        """Calculate monthly interest charge for a loan"""
        if loan.status not in ['ACTIVE', 'ARREARS']:
            return None
        
        # Get interest rate from ChargeConfiguration or fall back to loan's rate
        interest_rate = ChargeConfiguration.get_current_rate('INTEREST_RATE')
        if interest_rate is None:
            interest_rate = loan.interest_rate
        
        # Get principal balance at charge date
        principal_balance = loan.balance_outstanding
        
        # Calculate daily interest rate
        daily_rate = (interest_rate / 100) / 365
        
        # Get period (typically last month)
        period_end = charge_date
        period_start = period_end - timedelta(days=30)
        days_in_period = (period_end - period_start).days
        
        # Calculate interest for the period
        interest_amount = principal_balance * daily_rate * days_in_period
        
        return cls(
            loan=loan,
            charge_type='INTEREST',
            charge_amount=interest_amount.quantize(Decimal('0.01')),
            charge_date=charge_date,
            period_start=period_start,
            period_end=period_end,
            principal_balance=principal_balance,
            interest_rate=interest_rate,
            days_in_period=days_in_period
        )
    
    @classmethod
    def calculate_service_fee(cls, loan, charge_date):
        """Calculate monthly service fee for a loan"""
        if loan.status not in ['ACTIVE', 'ARREARS']:
            return None
        
        # Get service fee from ChargeConfiguration or fall back to loan's fee
        service_fee_amount = ChargeConfiguration.get_current_rate('SERVICE_FEE')
        if service_fee_amount is None:
            service_fee_amount = loan.monthly_service_fee
        
        # Get period
        period_end = charge_date
        period_start = period_end - timedelta(days=30)
        
        return cls(
            loan=loan,
            charge_type='SERVICE_FEE',
            charge_amount=service_fee_amount,
            charge_date=charge_date,
            period_start=period_start,
            period_end=period_end,
            principal_balance=loan.balance_outstanding,
            days_in_period=30
        )
    
    @classmethod
    def calculate_insurance_premium(cls, loan, charge_date):
        """Calculate monthly insurance premium for a loan"""
        if loan.status not in ['ACTIVE', 'ARREARS']:
            return None
        
        # Get insurance rate from ChargeConfiguration or fall back to default
        insurance_rate = ChargeConfiguration.get_current_rate('INSURANCE_RATE')
        if insurance_rate is None:
            insurance_rate = Decimal('1.0')  # Default 1%
        
        # Insurance is a percentage of the outstanding balance
        insurance_amount = loan.balance_outstanding * (insurance_rate / 100)
        
        # Get period
        period_end = charge_date
        period_start = period_end - timedelta(days=30)
        
        return cls(
            loan=loan,
            charge_type='INSURANCE',
            charge_amount=insurance_amount.quantize(Decimal('0.01')),
            charge_date=charge_date,
            period_start=period_start,
            period_end=period_end,
            principal_balance=loan.balance_outstanding,
            days_in_period=30
        )


class ChargeBatch(models.Model):
    """Batch processing for monthly charges"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('PARTIAL', 'Partial Success'),
    ]
    
    batch_reference = models.CharField(max_length=50, unique=True)
    charge_date = models.DateField()
    charge_types = models.CharField(max_length=100)  # Comma-separated charge types
    
    # Processing details
    total_loans = models.PositiveIntegerField(default=0)
    total_charges = models.PositiveIntegerField(default=0)
    processed_charges = models.PositiveIntegerField(default=0)
    failed_charges = models.PositiveIntegerField(default=0)
    waived_charges = models.PositiveIntegerField(default=0)
    
    # Amount totals
    total_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    processed_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    failed_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Status and timing
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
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
        related_name='charge_batches'
    )
    
    # Results
    success_details = models.JSONField(default=dict, blank=True)
    error_details = models.JSONField(default=dict, blank=True)
    
    class Meta:
        db_table = 'charge_batches'
        verbose_name = 'Charge Batch'
        verbose_name_plural = 'Charge Batches'
        ordering = ['-charge_date', '-created_at']
    
    def __str__(self):
        return f"Batch {self.batch_reference} - {self.charge_date}"
    
    def save(self, *args, **kwargs):
        if not self.batch_reference:
            self.batch_reference = f"CB{self.charge_date.strftime('%Y%m%d')}{timezone.now().strftime('%H%M%S')}"
        super().save(*args, **kwargs)
    
    @property
    def success_rate(self):
        """Calculate success rate"""
        if self.total_charges == 0:
            return 0
        return (self.processed_charges / self.total_charges) * 100
    
    @property
    def charge_types_list(self):
        """Get charge types as list"""
        return self.charge_types.split(',') if self.charge_types else []


class ChargeApplication(models.Model):
    """Track charge applications to loan balances"""
    
    charge = models.OneToOneField(MonthlyCharge, on_delete=models.CASCADE, related_name='application')
    
    # Balance details
    previous_balance = models.DecimalField(max_digits=12, decimal_places=2)
    new_balance = models.DecimalField(max_digits=12, decimal_places=2)
    charge_amount = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Staff and timing
    applied_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='charge_applications'
    )
    applied_at = models.DateTimeField(auto_now_add=True)
    
    # Notes
    notes = models.TextField(blank=True)
    
    class Meta:
        db_table = 'charge_applications'
        verbose_name = 'Charge Application'
        verbose_name_plural = 'Charge Applications'
        ordering = ['-applied_at']
    
    def __str__(self):
        return f"Application {self.charge.reference_number} - {self.applied_at}"


class ChargeWaiver(models.Model):
    """Track charge waivers"""
    
    charge = models.OneToOneField(MonthlyCharge, on_delete=models.CASCADE, related_name='waiver')
    
    # Waiver details
    reason = models.TextField()
    waiver_amount = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Staff and timing
    waived_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='charge_waivers'
    )
    waived_at = models.DateTimeField(auto_now_add=True)
    
    # Approval workflow
    approved_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='approved_waivers'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Notes
    notes = models.TextField(blank=True)
    
    class Meta:
        db_table = 'charge_waivers'
        verbose_name = 'Charge Waiver'
        verbose_name_plural = 'Charge Waivers'
        ordering = ['-waived_at']
    
    def __str__(self):
        return f"Waiver {self.charge.reference_number} - {self.waived_at}"


class ChargeConfiguration(models.Model):
    """Global configuration for charge calculations"""
    
    CONFIG_TYPES = [
        ('INTEREST_RATE', 'Default Interest Rate'),
        ('SERVICE_FEE', 'Default Service Fee'),
        ('INSURANCE_RATE', 'Insurance Rate'),
        ('LATE_FEE_RATE', 'Late Fee Rate'),
        ('PENALTY_RATE', 'Penalty Rate'),
    ]
    
    FREQUENCY_CHOICES = [
        ('ONCE', 'Once'),
        ('MONTHLY', 'Monthly'),
        ('QUARTERLY', 'Quarterly'),
        ('ANNUALLY', 'Annually'),
    ]
    
    CALCULATION_METHOD_CHOICES = [
        ('FIXED', 'Fixed Amount'),
        ('PERCENTAGE', 'Percentage'),
        ('TIERED', 'Tiered'),
    ]
    
    config_type = models.CharField(max_length=20, choices=CONFIG_TYPES, unique=True)
    value = models.DecimalField(max_digits=10, decimal_places=4)
    description = models.TextField(blank=True)
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default='ONCE')
    calculation_method = models.CharField(max_length=20, choices=CALCULATION_METHOD_CHOICES, default='FIXED')
    
    # Applicability
    applies_to_new_loans = models.BooleanField(default=True)
    applies_to_existing_loans = models.BooleanField(default=True)
    
    # Effective dates
    effective_from = models.DateField(default=date.today)
    effective_to = models.DateField(null=True, blank=True)
    
    # Staff
    created_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='created_charge_configs'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'charge_configurations'
        verbose_name = 'Charge Configuration'
        verbose_name_plural = 'Charge Configurations'
        ordering = ['config_type']
    
    def __str__(self):
        return f"{self.get_config_type_display()} - {self.value}%"
    
    @classmethod
    def get_current_rate(cls, config_type):
        """Get current rate for a configuration type"""
        try:
            config = cls.objects.filter(
                config_type=config_type,
                effective_from__lte=date.today()
            ).filter(
                Q(effective_to__gte=date.today()) | Q(effective_to__isnull=True)
            ).latest('effective_from')
            return config.value
        except cls.DoesNotExist:
            # Return default rates
            defaults = {
                'INTEREST_RATE': Decimal('15.0'),
                'SERVICE_FEE': Decimal('50.0'),
                'INSURANCE_RATE': Decimal('1.0'),
                'LATE_FEE_RATE': Decimal('5.0'),
                'PENALTY_RATE': Decimal('10.0'),
            }
            return defaults.get(config_type, Decimal('0'))
