"""
Forms for superuser dashboard functionality
"""

from django import forms
from django.contrib.auth.models import User, Group, Permission
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal

from apps.loans.models import LoanProduct
from apps.loans.models_charges import ChargeConfiguration
from apps.compliance.models import ComplianceReport


class StaffUserForm(forms.ModelForm):
    """Form for creating and editing staff users"""

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=False,
        help_text="Leave blank to keep current password"
    )

    groups = forms.ModelMultipleChoiceField(
        queryset=Group.objects.all(),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        required=False
    )

    permissions = forms.ModelMultipleChoiceField(
        queryset=Permission.objects.all(),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        required=False
    )

    is_active = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False,
        initial=True
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password', 'is_active']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # If editing existing user, don't require password
        if self.instance and self.instance.pk:
            self.fields['password'].required = False

        # Add help text for groups and permissions
        self.fields['groups'].help_text = "Select user groups"
        self.fields['permissions'].help_text = "Select specific permissions (optional)"

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Check if email is unique
            queryset = User.objects.filter(email=email)
            if self.instance and self.instance.pk:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise ValidationError("A user with this email already exists.")

        return email

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            # Check if username is unique
            queryset = User.objects.filter(username=username)
            if self.instance and self.instance.pk:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise ValidationError("A user with this username already exists.")

        return username

    def save(self, commit=True):
        user = super().save(commit=False)

        # Handle password
        if self.cleaned_data.get('password'):
            user.set_password(self.cleaned_data['password'])

        if commit:
            user.save()

            # Handle groups and permissions
            if self.cleaned_data.get('groups'):
                user.groups.set(self.cleaned_data['groups'])

            if self.cleaned_data.get('permissions'):
                user.user_permissions.set(self.cleaned_data['permissions'])

        return user


class UserEditForm(forms.ModelForm):
    """Simple form for editing user details in normal admin panel"""

    is_staff = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False,
        label="Staff Status"
    )

    is_superuser = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False,
        label="Superuser Status"
    )

    is_active = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False,
        label="Active"
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'is_superuser', 'is_active']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }


class InterestRateForm(forms.Form):
    """Form for updating interest rates"""
    
    loan_product = forms.ModelChoiceField(
        queryset=LoanProduct.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="Select Loan Product"
    )
    
    interest_rate = forms.DecimalField(
        max_digits=5,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'min': '0',
            'max': '100'
        }),
        help_text="Annual interest rate in percentage (0-100)"
    )
    
    effective_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        initial=date.today,
        help_text="Date when new rate becomes effective"
    )
    
    reason = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Reason for rate change'
        }),
        required=True,
        help_text="Explain why the rate is being changed"
    )
    
    def clean_interest_rate(self):
        rate = self.cleaned_data.get('interest_rate')
        if rate is not None:
            if rate < 0 or rate > 100:
                raise ValidationError("Interest rate must be between 0 and 100")
        return rate
    
    def clean_effective_date(self):
        effective_date = self.cleaned_data.get('effective_date')
        if effective_date and effective_date < date.today():
            raise ValidationError("Effective date cannot be in the past")
        return effective_date


class ChargeConfigForm(forms.ModelForm):
    """Form for charge configuration"""
    
    class Meta:
        model = ChargeConfiguration
        fields = [
            'config_type', 'value', 'description', 'applies_to_new_loans',
            'applies_to_existing_loans', 'effective_from', 'effective_to'
        ]
        widgets = {
            'config_type': forms.Select(attrs={'class': 'form-select'}),
            'value': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'applies_to_new_loans': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'applies_to_existing_loans': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'effective_from': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'effective_to': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }
    
    def clean_value(self):
        value = self.cleaned_data.get('value')
        if value is not None and value <= 0:
            raise ValidationError("Value must be positive")
        return value
    
    def clean(self):
        cleaned_data = super().clean()
        effective_from = cleaned_data.get('effective_from')
        effective_to = cleaned_data.get('effective_to')
        
        if effective_to and effective_from and effective_to <= effective_from:
            raise ValidationError("Effective to date must be after effective from date")
        
        return cleaned_data


class SystemSettingsForm(forms.Form):
    """Form for system settings"""
    
    company_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        required=False
    )
    
    company_email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control'}),
        required=False
    )
    
    company_phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        required=False
    )
    
    company_address = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        required=False
    )
    
    interest_rate = forms.DecimalField(
        max_digits=5,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01'
        }),
        required=False
    )
    
    max_loan_amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01'
        }),
        required=False
    )
    
    enable_notifications = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False
    )
    
    maintenance_mode = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False,
        help_text="Disable user access to the system"
    )


class LoanProductForm(forms.ModelForm):
    """Form for loan products"""
    
    class Meta:
        model = LoanProduct
        fields = [
            'name', 'description', 'minimum_amount', 'maximum_amount',
            'minimum_term_months', 'maximum_term_months', 'interest_rate',
            'interest_rate_type', 'initiation_fee', 'service_fee',
            'minimum_credit_score', 'minimum_income', 'fica_required',
            'employment_required'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'minimum_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'maximum_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'minimum_term_months': forms.NumberInput(attrs={'class': 'form-control'}),
            'maximum_term_months': forms.NumberInput(attrs={'class': 'form-control'}),
            'interest_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'interest_rate_type': forms.Select(attrs={'class': 'form-select'}),
            'initiation_fee': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'service_fee': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'minimum_credit_score': forms.NumberInput(attrs={'class': 'form-control'}),
            'minimum_income': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'fica_required': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'employment_required': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        minimum_amount = cleaned_data.get('minimum_amount')
        maximum_amount = cleaned_data.get('maximum_amount')
        
        if minimum_amount and maximum_amount and minimum_amount >= maximum_amount:
            raise ValidationError("Minimum amount must be less than maximum amount")
        
        return cleaned_data


class BulkActionForm(forms.Form):
    """Form for bulk operations"""
    
    ACTION_CHOICES = [
        ('', 'Select Action'),
        ('activate_users', 'Activate Users'),
        ('deactivate_users', 'Deactivate Users'),
        ('delete_users', 'Delete Users'),
        ('activate_loans', 'Activate Loans'),
        ('deactivate_loans', 'Deactivate Loans'),
        ('update_rates', 'Update Interest Rates'),
        ('send_notifications', 'Send Notifications'),
    ]
    
    TARGET_TYPE_CHOICES = [
        ('users', 'Users'),
        ('loans', 'Loans'),
        ('customers', 'Customers'),
    ]
    
    action = forms.ChoiceField(
        choices=ACTION_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    target_type = forms.ChoiceField(
        choices=TARGET_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    target_ids = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 5,
            'placeholder': 'Enter IDs separated by commas'
        }),
        help_text="Enter the IDs of items to process, separated by commas"
    )
    
    confirmation = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Type CONFIRM to proceed'
        }),
        help_text="Type 'CONFIRM' to proceed with bulk operation"
    )
    
    def clean_target_ids(self):
        target_ids = self.cleaned_data.get('target_ids', '')
        if not target_ids:
            raise ValidationError("Target IDs are required")
        
        try:
            id_list = [int(id.strip()) for id in target_ids.split(',') if id.strip()]
            if not id_list:
                raise ValidationError("At least one valid ID is required")
            return id_list
        except ValueError:
            raise ValidationError("Invalid ID format. Use comma-separated integers.")
    
    def clean_confirmation(self):
        confirmation = self.cleaned_data.get('confirmation', '')
        if confirmation.upper() != 'CONFIRM':
            raise ValidationError("Type 'CONFIRM' to proceed with bulk operation")
        return confirmation


class UserSearchForm(forms.Form):
    """Form for searching users"""
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by username, email, or name'
        })
    )
    
    group = forms.ModelChoiceField(
        queryset=Group.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="All Groups"
    )
    
    status = forms.ChoiceField(
        choices=[
            ('', 'All Status'),
            ('active', 'Active'),
            ('inactive', 'Inactive'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )


class RateUpdateForm(forms.Form):
    """Form for updating multiple rates"""
    
    rate_type = forms.ChoiceField(
        choices=[
            ('', 'Select Rate Type'),
            ('interest', 'Interest Rate'),
            ('service_fee', 'Service Fee'),
            ('initiation_fee', 'Initiation Fee'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    new_rate = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'min': '0'
        })
    )
    
    effective_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        initial=date.today
    )
    
    reason = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3
        }),
        required=True
    )
    
    def clean_new_rate(self):
        rate = self.cleaned_data.get('new_rate')
        if rate is not None and rate <= 0:
            raise ValidationError("Rate must be positive")
        return rate


class NotificationForm(forms.Form):
    """Form for sending notifications"""
    
    recipient_type = forms.ChoiceField(
        choices=[
            ('all_users', 'All Users'),
            ('staff_users', 'Staff Users'),
            ('customers', 'Customers'),
            ('specific_users', 'Specific Users'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 5
        })
    )
    
    specific_users = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Enter usernames separated by commas'
        })
    )
    
    send_email = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False,
        initial=True
    )
    
    def clean_specific_users(self):
        recipient_type = self.cleaned_data.get('recipient_type')
        specific_users = self.cleaned_data.get('specific_users', '')
        
        if recipient_type == 'specific_users' and not specific_users:
            raise ValidationError("Specific users are required when 'Specific Users' is selected")
        
        return specific_users


class ComplianceReportForm(forms.ModelForm):
    """Form for creating compliance reports"""
    
    class Meta:
        model = ComplianceReport
        fields = [
            'report_type', 'period_start', 'period_end', 'total_applications',
            'approved_loans', 'rejected_loans', 'total_disbursed', 'total_repayments',
            'active_loans', 'loans_in_arrears', 'written_off_loans', 'arrears_percentage',
            'average_interest_rate', 'maximum_interest_rate', 'fica_compliance_rate',
            'report_file', 'supporting_documents', 'status'
        ]
        widgets = {
            'report_type': forms.Select(attrs={'class': 'form-select'}),
            'period_start': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'period_end': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'total_applications': forms.NumberInput(attrs={'class': 'form-control'}),
            'approved_loans': forms.NumberInput(attrs={'class': 'form-control'}),
            'rejected_loans': forms.NumberInput(attrs={'class': 'form-control'}),
            'total_disbursed': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'total_repayments': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'active_loans': forms.NumberInput(attrs={'class': 'form-control'}),
            'loans_in_arrears': forms.NumberInput(attrs={'class': 'form-control'}),
            'written_off_loans': forms.NumberInput(attrs={'class': 'form-control'}),
            'arrears_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'average_interest_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'maximum_interest_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'fica_compliance_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'report_file': forms.FileInput(attrs={'class': 'form-control'}),
            'supporting_documents': forms.FileInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def clean_period_end(self):
        period_end = self.cleaned_data.get('period_end')
        period_start = self.cleaned_data.get('period_start')
        
        if period_end and period_start and period_end < period_start:
            raise ValidationError("Period end date must be after start date")
        
        return period_end


class ComplianceSearchForm(forms.Form):
    """Form for searching compliance reports and violations"""
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search reports, violations, or keywords'
        })
    )
    
    report_type = forms.ChoiceField(
        required=False,
        choices=[('', 'All Types')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    severity = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'All Severities'),
            ('LOW', 'Low'),
            ('MEDIUM', 'Medium'),
            ('HIGH', 'High'),
            ('CRITICAL', 'Critical'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    status = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'All Status'),
            ('OPEN', 'Open'),
            ('INVESTIGATING', 'Investigating'),
            ('RESOLVED', 'Resolved'),
            ('CLOSED', 'Closed'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    def clean_date_to(self):
        date_to = self.cleaned_data.get('date_to')
        date_from = self.cleaned_data.get('date_from')
        
        if date_to and date_from and date_to < date_from:
            raise ValidationError("End date must be after start date")
        
        return date_to


class ComplianceCheckForm(forms.Form):
    """Form for running compliance checks"""
    
    CHECK_TYPES = [
        ('', 'Select Check Type'),
        ('LOAN_PORTFOLIO', 'Loan Portfolio Review'),
        ('CUSTOMER_DUE_DILIGENCE', 'Customer Due Diligence'),
        ('INTEREST_RATE_COMPLIANCE', 'Interest Rate Compliance'),
        ('DOCUMENT_COMPLETENESS', 'Document Completeness'),
        ('REGULATORY_REPORTING', 'Regulatory Reporting'),
        ('ANTI_MONEY_LAUNDERING', 'Anti-Money Laundering'),
        ('DATA_PROTECTION', 'Data Protection Compliance'),
    ]
    
    check_type = forms.ChoiceField(
        choices=CHECK_TYPES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    date_from = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        initial=(timezone.now() - timedelta(days=30)).date()
    )
    
    date_to = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        initial=timezone.now().date()
    )
    
    include_resolved = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False,
        initial=False
    )
    
    generate_report = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False,
        initial=True
    )
    
    def clean_date_to(self):
        date_to = self.cleaned_data.get('date_to')
        date_from = self.cleaned_data.get('date_from')
        
        if date_to and date_from and date_to < date_from:
            raise ValidationError("End date must be after start date")
        
        return date_to




class ComplianceExportForm(forms.Form):
    """Form for exporting compliance data"""
    
    EXPORT_TYPES = [
        ('', 'Select Export Type'),
        ('REPORTS', 'Compliance Reports'),
        ('VIOLATIONS', 'Compliance Violations'),
        ('CHECKS', 'Compliance Checks'),
        ('SUMMARY', 'Compliance Summary'),
        ('FULL_AUDIT', 'Full Audit Trail'),
    ]
    
    export_type = forms.ChoiceField(
        choices=EXPORT_TYPES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    format_type = forms.ChoiceField(
        choices=[
            ('csv', 'CSV'),
            ('excel', 'Excel'),
            ('pdf', 'PDF'),
        ],
        initial='csv',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    include_details = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False,
        initial=True
    )
    
    def clean_date_to(self):
        date_to = self.cleaned_data.get('date_to')
        date_from = self.cleaned_data.get('date_from')
        
        if date_to and date_from and date_to < date_from:
            raise ValidationError("End date must be after start date")
        
        return date_to
