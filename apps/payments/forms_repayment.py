"""
Forms for repayment capture functionality
"""

from django import forms
from django.core.exceptions import ValidationError
from .models import Payment, PaymentMethod, RepaymentSource, RepaymentImport, RepaymentBatch
from apps.loans.models import Loan
from decimal import Decimal
from datetime import datetime


class ManualRepaymentForm(forms.ModelForm):
    """Form for manual repayment entry"""
    
    class Meta:
        model = Payment
        fields = [
            'loan', 'amount', 'payment_method', 'payment_date',
            'reference_number', 'transaction_id', 'payer_name', 
            'payer_reference', 'notes'
        ]
        widgets = {
            'loan': forms.Select(attrs={'class': 'form-select'}),
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0.01',
                'placeholder': 'Enter repayment amount'
            }),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
            'payment_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local',
                'placeholder': 'Select payment date and time'
            }),
            'reference_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter reference number'
            }),
            'transaction_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter transaction ID'
            }),
            'payer_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter payer name'
            }),
            'payer_reference': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter payer reference'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter any notes'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Filter payment methods to active ones
        self.fields['payment_method'].queryset = PaymentMethod.objects.filter(is_active=True)
        
        # Filter loans based on user permissions
        if user and not user.is_superuser:
            self.fields['loan'].queryset = Loan.objects.filter(
                # Add any user-specific filtering here
            ).select_related('customer')
        
        # Set default payment date to now
        if not self.initial.get('payment_date'):
            self.fields['payment_date'].initial = datetime.now()
    
    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount and amount <= 0:
            raise ValidationError('Repayment amount must be greater than 0')
        return amount
    
    def clean_loan(self):
        loan = self.cleaned_data.get('loan')
        if loan:
            # Check if loan is active
            if loan.status not in ['ACTIVE', 'ARREARS']:
                raise ValidationError('Repayments can only be made for active loans')
            
            # Check if there's any outstanding balance
            if loan.balance_outstanding <= 0:
                raise ValidationError('This loan has no outstanding balance')
        return loan
    
    def clean(self):
        cleaned_data = super().clean()
        loan = cleaned_data.get('loan')
        amount = cleaned_data.get('amount')
        
        if loan and amount:
            # Check if repayment exceeds outstanding balance
            if amount > loan.balance_outstanding:
                raise ValidationError(f'Repayment amount cannot exceed outstanding balance of R{loan.balance_outstanding:.2f}')
        
        return cleaned_data


class CSVUploadForm(forms.ModelForm):
    """Form for CSV upload of repayments"""
    
    class Meta:
        model = RepaymentBatch
        fields = ['source', 'csv_file']
        widgets = {
            'source': forms.Select(attrs={'class': 'form-select'}),
            'csv_file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.csv',
                'placeholder': 'Select CSV file'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filter to CSV upload sources only
        self.fields['source'].queryset = RepaymentSource.objects.filter(
            source_type='CSV_UPLOAD',
            is_active=True
        )
    
    def clean_csv_file(self):
        csv_file = self.cleaned_data.get('csv_file')
        if csv_file:
            if not csv_file.name.endswith('.csv'):
                raise ValidationError('Please upload a CSV file')
            
            if csv_file.size > 10 * 1024 * 1024:  # 10MB limit
                raise ValidationError('CSV file size cannot exceed 10MB')
        
        return csv_file


class RepaymentSourceForm(forms.ModelForm):
    """Form for managing API connector sources"""
    
    class Meta:
        model = RepaymentSource
        fields = [
            'name', 'source_type', 'description', 'is_active',
            'api_endpoint', 'api_credentials', 'api_headers', 
            'api_mapping', 'auto_sync', 'sync_frequency'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'source_type': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'api_endpoint': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://api.example.com/repayments'
            }),
            'api_credentials': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': '{"api_key": "your_key", "secret": "your_secret"}'
            }),
            'api_headers': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': '{"Authorization": "Bearer token", "Content-Type": "application/json"}'
            }),
            'api_mapping': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': '{"amount": "payment_amount", "reference": "payment_ref", "date": "payment_date"}'
            }),
            'auto_sync': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'sync_frequency': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def clean_api_credentials(self):
        credentials = self.cleaned_data.get('api_credentials')
        if credentials:
            try:
                import json
                json.loads(credentials)
            except json.JSONDecodeError:
                raise ValidationError('API credentials must be valid JSON')
        return credentials
    
    def clean_api_headers(self):
        headers = self.cleaned_data.get('api_headers')
        if headers:
            try:
                import json
                json.loads(headers)
            except json.JSONDecodeError:
                raise ValidationError('API headers must be valid JSON')
        return headers
    
    def clean_api_mapping(self):
        mapping = self.cleaned_data.get('api_mapping')
        if mapping:
            try:
                import json
                json.loads(mapping)
            except json.JSONDecodeError:
                raise ValidationError('API mapping must be valid JSON')
        return mapping


class RepaymentSearchForm(forms.Form):
    """Form for searching repayments"""
    
    SEARCH_CHOICES = [
        ('all', 'All Repayments'),
        ('manual', 'Manual Entry'),
        ('csv_upload', 'CSV Upload'),
        ('api_sync', 'API Sync'),
    ]
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by reference, loan, or customer'
        })
    )
    
    source_type = forms.ChoiceField(
        required=False,
        choices=[('', 'All Sources')] + RepaymentSource.SOURCE_TYPES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'All Statuses')] + Payment.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    amount_min = forms.DecimalField(
        required=False,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'placeholder': 'Min amount'
        })
    )
    
    amount_max = forms.DecimalField(
        required=False,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'placeholder': 'Max amount'
        })
    )
