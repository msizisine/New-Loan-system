from django import forms
from django.core.exceptions import ValidationError
from .models import LoanDisbursement, Loan
from .payment_services import PaymentServiceFactory


class DisbursementForm(forms.ModelForm):
    """Form for creating and editing loan disbursements"""
    
    class Meta:
        model = LoanDisbursement
        fields = [
            'disbursement_amount',
            'method',
            'bank_name',
            'bank_account_number',
            'bank_account_type',
            'bank_branch_code',
            'bank_account_holder',
            'notes'
        ]
        widgets = {
            'disbursement_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0.01',
                'placeholder': 'Enter disbursement amount'
            }),
            'method': forms.Select(attrs={
                'class': 'form-select'
            }),
            'bank_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter bank name'
            }),
            'bank_account_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter account number'
            }),
            'bank_account_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'bank_branch_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter branch code'
            }),
            'bank_account_holder': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter account holder name'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter any additional notes'
            })
        }
    
    def __init__(self, *args, **kwargs):
        self.loan = kwargs.pop('loan', None)
        super().__init__(*args, **kwargs)
        
        if self.loan:
            # Set maximum disbursement amount
            max_amount = self.loan.principal_amount - self.loan.amount_disbursed
            self.fields['disbursement_amount'].widget.attrs['max'] = str(max_amount)
            
            # Pre-fill bank details from customer if available
            customer = self.loan.customer
            if hasattr(customer, 'bank_name') and customer.bank_name:
                self.fields['bank_name'].initial = customer.bank_name
            if hasattr(customer, 'bank_account_number') and customer.bank_account_number:
                self.fields['bank_account_number'].initial = customer.bank_account_number
            if hasattr(customer, 'bank_account_type') and customer.bank_account_type:
                self.fields['bank_account_type'].initial = customer.bank_account_type
            if hasattr(customer, 'bank_branch_code') and customer.bank_branch_code:
                self.fields['bank_branch_code'].initial = customer.bank_branch_code
            
            # Set account holder name
            self.fields['bank_account_holder'].initial = customer.full_name
        
        # Make bank fields required for EFT methods
        self.fields['bank_name'].required = False
        self.fields['bank_account_number'].required = False
        self.fields['bank_account_type'].required = False
        self.fields['bank_branch_code'].required = False
        self.fields['bank_account_holder'].required = False
        
        # Add help text for method selection
        self.fields['method'].help_text = "Select the payment method for this disbursement"
    
    def clean(self):
        cleaned_data = super().clean()
        method = cleaned_data.get('method')
        
        # Bank details are required for EFT methods and online payment providers
        if method in ['EFT', 'OZOW', 'BANK_DEPOSIT', 'STRIPE', 'PAYGATE', 'PAYFAST', 'YOCO', 'PEACH_PAYMENTS', 'SILVERTAP']:
            required_fields = ['bank_name', 'bank_account_number', 'bank_account_type', 
                            'bank_branch_code', 'bank_account_holder']
            
            for field in required_fields:
                if not cleaned_data.get(field):
                    self.add_error(field, f'This field is required for {method} disbursements')
        
        return cleaned_data
    
    def clean_disbursement_amount(self):
        amount = self.cleaned_data['disbursement_amount']
        
        if self.loan:
            max_amount = self.loan.principal_amount - self.loan.amount_disbursed
            if amount > max_amount:
                raise ValidationError(f'Disbursement amount cannot exceed R{max_amount:,.2f}')
        
        if amount <= 0:
            raise ValidationError('Disbursement amount must be greater than 0')
        
        return amount


class DisbursementProcessForm(forms.ModelForm):
    """Form for processing disbursements"""
    
    class Meta:
        model = LoanDisbursement
        fields = ['notes']
        widgets = {
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter processing notes (optional)'
            })
        }


class DisbursementProofForm(forms.ModelForm):
    """Form for uploading disbursement proof documents"""
    
    class Meta:
        model = LoanDisbursement
        fields = ['proof_document', 'notes']
        widgets = {
            'proof_document': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.jpg,.jpeg,.png,.doc,.docx'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Enter notes about this proof document'
            })
        }
    
    def clean_proof_document(self):
        document = self.cleaned_data.get('proof_document')
        if document:
            # Check file size (max 5MB)
            if document.size > 5 * 1024 * 1024:
                raise ValidationError('File size cannot exceed 5MB')
            
            # Check file extension
            allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.doc', '.docx']
            file_extension = document.name.lower().split('.')[-1]
            if f'.{file_extension}' not in allowed_extensions:
                raise ValidationError('Only PDF, JPG, PNG, and DOC files are allowed')
        
        return document


class DisbursementSearchForm(forms.Form):
    """Form for searching disbursements"""
    
    STATUS_CHOICES = [('', 'All Statuses')] + LoanDisbursement.DISBURSEMENT_STATUS_CHOICES
    METHOD_CHOICES = [('', 'All Methods')] + LoanDisbursement.DISBURSEMENT_METHOD_CHOICES
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by loan number, customer name, or reference'
        })
    )
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    method = forms.ChoiceField(
        choices=METHOD_CHOICES,
        required=False,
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
