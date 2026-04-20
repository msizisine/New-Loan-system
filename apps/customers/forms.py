from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from .models import Customer


class CustomerLoginForm(AuthenticationForm):
    """Custom login form for customers"""
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email address or ID number',
            'autofocus': True
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Email or ID Number'
        self.fields['password'].label = 'Password'


class LoanVerificationForm(forms.Form):
    """Form for loan verification before registration"""
    loan_account_number = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your loan account number or ID number',
            'autofocus': True
        }),
        label='Loan Account Number or ID Number'
    )


class PasswordSetupForm(forms.Form):
    """Form for setting up password during registration"""
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Create a password'
        }),
        label='Password',
        required=True
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm your password'
        }),
        label='Confirm Password',
        required=True
    )
    
    def clean_confirm_password(self):
        password = self.cleaned_data.get('password')
        confirm_password = self.cleaned_data.get('confirm_password')
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError('Passwords do not match')
        
        return confirm_password


class CustomerRegistrationForm(forms.ModelForm):
    """Customer registration form"""
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Create a password'
        })
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm your password'
        })
    )
    
    class Meta:
        model = Customer
        fields = [
            'first_name', 'last_name', 'south_african_id', 'contact_number',
            'email_address', 'physical_address', 'employer_name',
            'monthly_income'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
            'south_african_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'South African ID number'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone number'}),
            'email_address': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'}),
            'physical_address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Physical address'}),
            'employer_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Employer name'}),
            'monthly_income': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Monthly income'}),
        }
    
    def clean_confirm_password(self):
        password = self.cleaned_data.get('password')
        confirm_password = self.cleaned_data.get('confirm_password')
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError('Passwords do not match')
        
        return confirm_password
    
    def clean_email_address(self):
        email = self.cleaned_data.get('email_address')
        
        # Check if email already exists
        if Customer.objects.filter(email_address=email).exists():
            raise forms.ValidationError('A customer with this email address already exists')
        
        return email
    
    def clean_south_african_id(self):
        south_african_id = self.cleaned_data.get('south_african_id')
        
        # Check if ID number already exists
        if Customer.objects.filter(south_african_id=south_african_id).exists():
            raise forms.ValidationError('A customer with this ID number already exists')
        
        return south_african_id
    
    def save(self, commit=True, username=None):
        customer = super().save(commit=False)
        
        # Create Django user account with provided username
        user = User.objects.create_user(
            username=username or customer.email_address,
            email=customer.email_address,
            password=self.cleaned_data['password'],
            first_name=customer.first_name,
            last_name=customer.last_name
        )
        
        customer.user = user
        
        if commit:
            customer.save()
        
        return customer


class CustomerProfileForm(forms.ModelForm):
    """Customer profile update form"""
    class Meta:
        model = Customer
        fields = [
            'contact_number', 'email_address', 'physical_address',
            'employer_name', 'monthly_income'
        ]
        widgets = {
            'contact_number': forms.TextInput(attrs={'class': 'form-control'}),
            'email_address': forms.EmailInput(attrs={'class': 'form-control'}),
            'physical_address': forms.TextInput(attrs={'class': 'form-control'}),
            'employer_name': forms.TextInput(attrs={'class': 'form-control'}),
            'monthly_income': forms.NumberInput(attrs={'class': 'form-control'}),
        }
