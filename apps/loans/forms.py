from django import forms
from django.core.validators import RegexValidator
from .models_extended import OnlineLoanApplication, BankStatement


class OnlineLoanApplicationForm(forms.ModelForm):
    """Comprehensive loan application form"""

    # Add separate fields for country code and phone number
    cellphone_country_code = forms.CharField(
        max_length=5,
        initial='+27',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+27',
            'style': 'width: 60px; text-align: center; font-weight: bold;'
        }),
        required=True
    )

    cellphone_number_only = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '083 123 4567'
        }),
        required=True,
        help_text='Enter your phone number (e.g., 083 123 4567)'
    )

    class Meta:
        model = OnlineLoanApplication
        fields = [
            'title', 'first_name', 'last_name', 'id_number', 'nationality',
            'gender', 'race', 'address_street', 'address_town', 'address_postcode',
            'cellphone_number', 'emailaddress', 'employer_name', 'employee_number',
            'employer_contact', 'pay_day', 'gross_pay', 'net_pay', 'deductions',
            'expenses_loans', 'expense_transport', 'expense_groceries',
            'expenses_cellphone', 'expense_other', 'required_loan',
            'next_of_kin', 'next_of_kinco', 'Loan_period', 'purpose',
            'support_doc', 'support_doc1', 'support_doc2', 'support_doc3',
            'affordability', 'confirmation'
        ]
        widgets = {
            'title': forms.Select(attrs={'class': 'form-select'}),
            'nationality': forms.Select(attrs={'class': 'form-select'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'race': forms.Select(attrs={'class': 'form-select'}),
            'pay_day': forms.Select(attrs={'class': 'form-select'}),
            'Loan_period': forms.Select(attrs={'class': 'form-select'}),
            'affordability': forms.Select(attrs={'class': 'form-select'}),
            'address_street': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter street address'}),
            'address_town': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter town/city'}),
            'address_postcode': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter postal code'}),
            'cellphone_number': forms.HiddenInput(),
            'emailaddress': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter email address'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter first name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter last name'}),
            'id_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter 13-digit SA ID number'}),
            'employer_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter employer name'}),
            'employee_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter employee number'}),
            'employer_contact': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter employer contact'}),
            'next_of_kin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter next of kin name'}),
            'next_of_kinco': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter next of kin contact'}),
            'gross_pay': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter gross monthly income'}),
            'net_pay': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter net monthly income'}),
            'deductions': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter monthly deductions'}),
            'expenses_loans': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter monthly loan repayments'}),
            'expense_transport': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter transport costs'}),
            'expense_groceries': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter grocery expenses'}),
            'expenses_cellphone': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter cellphone costs'}),
            'expense_other': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter other expenses'}),
            'required_loan': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter required loan amount'}),
            'purpose': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Enter the purpose of this loan', 'rows': 3}),
            'confirmation': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Add Bootstrap classes to all fields
        for field_name, field in self.fields.items():
            if hasattr(field, 'widget'):
                if not hasattr(field.widget, 'attrs'):
                    field.widget.attrs = {}
                if 'class' not in field.widget.attrs:
                    field.widget.attrs['class'] = 'form-control'
        
        # Make some fields required
        required_fields = [
            'title', 'last_name', 'cellphone_country_code', 'cellphone_number_only', 'address_street',
            'address_town', 'address_postcode', 'employer_contact',
            'net_pay', 'required_loan', 'next_of_kin', 'next_of_kinco', 'confirmation'
        ]
        
        for field_name in required_fields:
            if field_name in self.fields:
                self.fields[field_name].required = True
        
        # Make affordability field optional
        if 'affordability' in self.fields:
            self.fields['affordability'].required = False
        
        # Add help text for important fields
        self.fields['id_number'].help_text = 'South African ID number (13 digits)'
        self.fields['cellphone_number'].help_text = 'South African cellphone number (e.g., +27 83 123 4567)'
        self.fields['gross_pay'].help_text = 'Total gross monthly income before deductions'
        self.fields['net_pay'].help_text = 'Take-home pay after all deductions'
        self.fields['required_loan'].help_text = 'Amount you wish to borrow (R)'
        self.fields['confirmation'].help_text = 'I confirm that all information provided is true and correct'
    
    def clean(self):
        cleaned_data = super().clean()
        country_code = cleaned_data.get('cellphone_country_code', '+27')
        phone_number = cleaned_data.get('cellphone_number_only', '')

        # Combine country code and phone number
        if country_code and phone_number:
            # Remove spaces from phone number
            phone_cleaned = phone_number.replace(' ', '').replace('-', '')

            # Ensure phone number starts with 0 if country code is +27
            if country_code == '+27' and not phone_cleaned.startswith('0'):
                phone_cleaned = '0' + phone_cleaned

            # Combine to full international format
            full_number = country_code + phone_cleaned[1:] if phone_cleaned.startswith('0') else country_code + phone_cleaned

            # Validate the full number
            cleaned_phone = ''.join(c for c in full_number if c.isdigit() or c == '+')

            # Validate format
            if not cleaned_phone.startswith('+27'):
                raise forms.ValidationError('Please enter a valid South African cellphone number')

            if len(cleaned_phone.replace('+', '')) not in [10, 11]:
                raise forms.ValidationError('Please enter a valid 10-digit South African cellphone number')

            # Set the combined value to the actual model field
            cleaned_data['cellphone_number'] = full_number

        return cleaned_data

    def clean_emailaddress(self):
        """Validate email address"""
        email = self.cleaned_data.get('emailaddress', '')
        if email:
            # Basic email format validation
            if '@' not in email:
                raise forms.ValidationError('Please enter a valid email address with @ symbol')

            # Check for common invalid patterns
            if email.count('@') != 1:
                raise forms.ValidationError('Please enter a valid email address')

            local, domain = email.rsplit('@', 1)

            # Check local part is not empty
            if not local:
                raise forms.ValidationError('Email address cannot be empty before @')

            # Check domain has at least one dot
            if '.' not in domain:
                raise forms.ValidationError('Please enter a valid email domain (e.g., gmail.com)')

            # Check domain extension is valid
            domain_parts = domain.rsplit('.', 1)
            if len(domain_parts) < 2 or len(domain_parts[1]) < 2:
                raise forms.ValidationError('Please enter a valid email domain extension')

            # Check for common typos
            invalid_domains = ['mobi-cafe.co.za']  # Add known invalid domains
            if domain.lower() in invalid_domains:
                raise forms.ValidationError('Please enter a valid email address (e.g., yourname@gmail.com)')

        return email
    
    def clean_id_number(self):
        """Validate South African ID number"""
        id_number = self.cleaned_data.get('id_number')
        if id_number:
            id_str = str(id_number)
            if len(id_str) != 13:
                raise forms.ValidationError('South African ID number must be 13 digits')
            
            # Check if all characters are digits
            if not id_str.isdigit():
                raise forms.ValidationError('South African ID number must contain only digits')
            
            # South African ID checksum validation (Luhn algorithm variant)
            try:
                digits = [int(d) for d in id_str]
                
                # Calculate checksum using the correct SA ID algorithm
                total = 0
                for i in range(12):
                    if i % 2 == 0:
                        # Even position (0-based): add digit
                        total += digits[i]
                    else:
                        # Odd position: multiply by 2 and sum digits
                        doubled = digits[i] * 2
                        if doubled > 9:
                            doubled = (doubled // 10) + (doubled % 10)
                        total += doubled
                
                # Calculate check digit
                check_digit = (10 - (total % 10)) % 10
                
                if check_digit != digits[12]:
                    raise forms.ValidationError('Invalid South African ID number')
                    
            except (ValueError, IndexError):
                raise forms.ValidationError('Invalid South African ID number format')
        
        return id_number
    
    def clean(self):
        """Cross-field validation"""
        cleaned_data = super().clean()
        
        net_pay = cleaned_data.get('net_pay', 0)
        total_expenses = (
            cleaned_data.get('expenses_loans', 0) +
            cleaned_data.get('expense_transport', 0) +
            cleaned_data.get('expense_groceries', 0) +
            cleaned_data.get('expenses_cellphone', 0) +
            cleaned_data.get('expense_other', 0) +
            cleaned_data.get('deductions', 0)
        )
        required_loan = cleaned_data.get('required_loan', 0)
        
        # Check affordability
        if total_expenses > (net_pay * 0.6):
            raise forms.ValidationError(
                'Total expenses exceed 60% of your net income. This exceeds NCR affordability guidelines.'
            )
        
        # Check loan amount vs income
        if required_loan > (net_pay * 3):
            raise forms.ValidationError(
                'Loan amount exceeds 3 times your monthly income. Please reduce the loan amount.'
            )
        
        # Check disposable income
        disposable_income = net_pay - total_expenses
        if disposable_income <= 0:
            raise forms.ValidationError(
                'Your expenses exceed your income. Please review your financial information.'
            )
        
        # Check confirmation
        if not cleaned_data.get('confirmation'):
            raise forms.ValidationError(
                'You must confirm that all information provided is true and correct.'
            )
        
        return cleaned_data


class DocumentUploadForm(forms.ModelForm):
    """Form for uploading FICA documents"""
    
    class Meta:
        model = OnlineLoanApplication
        fields = ['support_doc', 'support_doc1', 'support_doc2', 'support_doc3']
        widgets = {
            'support_doc': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.jpg,.jpeg,.png'}),
            'support_doc1': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.jpg,.jpeg,.png'}),
            'support_doc2': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.jpg,.jpeg,.png'}),
            'support_doc3': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.jpg,.jpeg,.png'}),
        }
    
    def clean_support_doc(self):
        """Validate ID document"""
        doc = self.cleaned_data.get('support_doc')
        if doc:
            if doc.size > 5 * 1024 * 1024:  # 5MB limit
                raise forms.ValidationError('File size must be less than 5MB')
            
            allowed_types = ['application/pdf', 'image/jpeg', 'image/png', 'image/jpg']
            if doc.content_type not in allowed_types:
                raise forms.ValidationError('Only PDF, JPG, and PNG files are allowed')
        
        return doc
    
    def clean_support_doc1(self):
        """Validate proof of residence"""
        doc = self.cleaned_data.get('support_doc1')
        if doc:
            if doc.size > 5 * 1024 * 1024:
                raise forms.ValidationError('File size must be less than 5MB')
            
            allowed_types = ['application/pdf', 'image/jpeg', 'image/png', 'image/jpg']
            if doc.content_type not in allowed_types:
                raise forms.ValidationError('Only PDF, JPG, and PNG files are allowed')
        
        return doc
    
    def clean_support_doc2(self):
        """Validate payslips"""
        doc = self.cleaned_data.get('support_doc2')
        if doc:
            if doc.size > 10 * 1024 * 1024:  # 10MB limit for payslips
                raise forms.ValidationError('File size must be less than 10MB')
            
            allowed_types = ['application/pdf', 'image/jpeg', 'image/png', 'image/jpg']
            if doc.content_type not in allowed_types:
                raise forms.ValidationError('Only PDF, JPG, and PNG files are allowed')
        
        return doc
    
    def clean_support_doc3(self):
        """Validate bank statements"""
        doc = self.cleaned_data.get('support_doc3')
        if doc:
            if doc.size > 10 * 1024 * 1024:  # 10MB limit for bank statements
                raise forms.ValidationError('File size must be less than 10MB')
            
            allowed_types = ['application/pdf', 'image/jpeg', 'image/png', 'image/jpg']
            if doc.content_type not in allowed_types:
                raise forms.ValidationError('Only PDF, JPG, and PNG files are allowed')
        
        return doc
