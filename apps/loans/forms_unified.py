from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError


class UnifiedLoginForm(AuthenticationForm):
    """Unified login form for all user types"""
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email, username, or ID number',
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
        self.fields['username'].label = 'Email, Username, or ID Number'
        self.fields['password'].label = 'Password'
    
    def clean_username(self):
        """Clean username to handle various input formats"""
        username = self.cleaned_data.get('username')
        
        # Try to find user by email, username, or customer ID number
        user = None
        
        # Try email first
        try:
            user = User.objects.get(email=username)
        except User.DoesNotExist:
            pass
        
        # Try username
        if not user:
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                pass
        
        # Try customer ID number (for customers without Django user)
        if not user:
            try:
                from apps.customers.models import Customer
                customer = Customer.objects.get(south_african_id=username)
                if customer.user:
                    user = customer.user
            except Customer.DoesNotExist:
                pass
        
        if user:
            return user.username
        
        return username


class UnifiedRegistrationForm(forms.ModelForm):
    """Unified registration form for customers"""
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
    user_type = forms.ChoiceField(
        choices=[
            ('customer', 'Customer - Apply for loans'),
            ('staff', 'Staff Member - Manage loans'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        initial='customer'
    )
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'}),
        }
    
    def clean_confirm_password(self):
        password = self.cleaned_data.get('password')
        confirm_password = self.cleaned_data.get('confirm_password')
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError('Passwords do not match')
        
        return confirm_password
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('A user with this email address already exists')
        
        return email
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        user.username = self.cleaned_data['email']
        
        # Set staff status based on user type
        user_type = self.cleaned_data.get('user_type', 'customer')
        user.is_staff = (user_type == 'staff')
        
        if commit:
            user.save()
            
            # Create customer profile if it's a customer
            if user_type == 'customer':
                from apps.customers.models import Customer
                Customer.objects.create(
                    user=user,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    email_address=user.email
                )
        
        return user
