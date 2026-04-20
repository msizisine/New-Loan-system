"""
Forms for monthly charge management
"""

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date
from .models_charges import (
    MonthlyCharge, ChargeBatch, ChargeWaiver, ChargeConfiguration
)


class ChargeProcessingForm(forms.Form):
    """Form for processing monthly charges"""
    
    charge_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        initial=date.today,
        help_text="Date for which charges will be calculated"
    )
    
    charge_types = forms.MultipleChoiceField(
        choices=MonthlyCharge.CHARGE_TYPES,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        initial=['INTEREST', 'SERVICE_FEE', 'INSURANCE'],
        help_text="Select charge types to process"
    )
    
    loan_ids = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Enter loan IDs separated by commas (optional)'
        }),
        help_text="Optional: Process charges for specific loans only"
    )
    
    def clean_charge_date(self):
        charge_date = self.cleaned_data.get('charge_date')
        if charge_date > date.today():
            raise ValidationError("Charge date cannot be in the future")
        return charge_date
    
    def clean_loan_ids(self):
        loan_ids = self.cleaned_data.get('loan_ids', '').strip()
        if loan_ids:
            try:
                loan_id_list = [int(id.strip()) for id in loan_ids.split(',') if id.strip()]
                return loan_id_list
            except ValueError:
                raise ValidationError("Invalid loan IDs format. Use comma-separated integers.")
        return []


class ChargeWaiverForm(forms.ModelForm):
    """Form for waiving charges"""
    
    class Meta:
        model = ChargeWaiver
        fields = ['reason', 'notes']
        widgets = {
            'reason': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter reason for waiving this charge'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Additional notes (optional)'
            }),
        }
    
    def clean_reason(self):
        reason = self.cleaned_data.get('reason')
        if not reason or len(reason.strip()) < 10:
            raise ValidationError("Reason must be at least 10 characters long")
        return reason.strip()


class ChargeConfigurationForm(forms.ModelForm):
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
        if value <= 0:
            raise ValidationError("Value must be positive")
        return value
    
    def clean(self):
        cleaned_data = super().clean()
        effective_from = cleaned_data.get('effective_from')
        effective_to = cleaned_data.get('effective_to')
        
        if effective_to and effective_from and effective_to <= effective_from:
            raise ValidationError("Effective to date must be after effective from date")
        
        return cleaned_data


class ChargeSearchForm(forms.Form):
    """Form for searching charges"""
    
    charge_type = forms.ChoiceField(
        required=False,
        choices=[('', 'All Types')] + MonthlyCharge.CHARGE_TYPES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'All Statuses')] + MonthlyCharge.STATUS_CHOICES,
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
    
    loan_id = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Loan ID'})
    )
    
    reference_number = forms.CharField(
        required=False,
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Reference number'
        })
    )
    
    def clean_date_to(self):
        date_to = self.cleaned_data.get('date_to')
        date_from = self.cleaned_data.get('date_from')
        
        if date_to and date_from and date_to < date_from:
            raise ValidationError("To date must be after from date")
        
        return date_to


class BatchSearchForm(forms.Form):
    """Form for searching charge batches"""
    
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'All Statuses')] + ChargeBatch.STATUS_CHOICES,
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
    
    charge_types = forms.MultipleChoiceField(
        required=False,
        choices=MonthlyCharge.CHARGE_TYPES,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'})
    )
    
    def clean_date_to(self):
        date_to = self.cleaned_data.get('date_to')
        date_from = self.cleaned_data.get('date_from')
        
        if date_to and date_from and date_to < date_from:
            raise ValidationError("To date must be after from date")
        
        return date_to


class ManualChargeForm(forms.Form):
    """Form for creating manual charges"""
    
    loan_id = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    charge_type = forms.ChoiceField(
        choices=MonthlyCharge.CHARGE_TYPES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    charge_amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'min': '0.01'
        })
    )
    
    charge_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        initial=date.today
    )
    
    period_start = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    period_end = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3
        })
    )
    
    def clean_charge_amount(self):
        amount = self.cleaned_data.get('charge_amount')
        if amount <= 0:
            raise ValidationError("Charge amount must be positive")
        return amount
    
    def clean(self):
        cleaned_data = super().clean()
        period_start = cleaned_data.get('period_start')
        period_end = cleaned_data.get('period_end')
        
        if period_start and period_end and period_start >= period_end:
            raise ValidationError("Period start must be before period end")
        
        return cleaned_data


class ChargeBulkActionForm(forms.Form):
    """Form for bulk actions on charges"""
    
    action = forms.ChoiceField(
        choices=[
            ('', 'Select Action'),
            ('apply', 'Apply Charges'),
            ('waive', 'Waive Charges'),
            ('delete', 'Delete Charges'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    charge_ids = forms.CharField(
        widget=forms.HiddenInput()
    )
    
    waiver_reason = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Reason for waiving charges (required if waiving)'
        })
    )
    
    def clean_charge_ids(self):
        charge_ids = self.cleaned_data.get('charge_ids', '')
        if not charge_ids:
            raise ValidationError("No charges selected")
        
        try:
            charge_id_list = [int(id.strip()) for id in charge_ids.split(',') if id.strip()]
            return charge_id_list
        except ValueError:
            raise ValidationError("Invalid charge IDs")
    
    def clean(self):
        cleaned_data = super().clean()
        action = cleaned_data.get('action')
        waiver_reason = cleaned_data.get('waiver_reason')
        
        if action == 'waive' and not waiver_reason:
            raise ValidationError("Reason is required when waiving charges")
        
        return cleaned_data
