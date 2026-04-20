"""
Service for creating loans from accepted loan agreements
"""

from django.utils import timezone
from decimal import Decimal
from .models import Loan, LoanApplication, LoanProduct
from .notification_service import NotificationService


class LoanCreationService:
    """Service to handle loan creation from accepted agreements"""
    
    @staticmethod
    def create_loan_from_application(application, acceptance_method='OTP'):
        """
        Create a loan from an accepted loan application
        
        Args:
            application: LoanApplication object
            acceptance_method: 'OTP' or 'SIGNATURE'
            
        Returns:
            tuple: (success: bool, loan: Loan or None, message: str)
        """
        try:
            # Check if application is approved
            if application.status != 'APPROVED':
                return False, None, "Application must be approved before creating loan"
            
            # Check if loan already exists for this application
            if hasattr(application, 'loan') and application.loan:
                return False, None, "Loan already exists for this application"
            
            # Get loan product
            loan_product = application.loan_product
            
            # Calculate loan details
            principal_amount = application.approved_amount or application.requested_amount
            term_months = application.approved_term_months or application.requested_term_months
            interest_rate = application.approved_interest_rate or loan_product.interest_rate
            
            # Calculate monthly payment using loan product method
            monthly_payment = loan_product.calculate_monthly_payment(principal_amount, term_months)
            
            # Calculate total repayment
            total_repayment = monthly_payment * term_months
            
            # Create the loan
            loan = Loan.objects.create(
                loan_application=application,
                customer=application.customer,
                loan_product=loan_product,
                south_african_id=application.customer.south_african_id if application.customer and application.customer.south_african_id else None,
                principal_amount=principal_amount,
                term_months=term_months,
                interest_rate=interest_rate,
                monthly_payment=monthly_payment,
                total_repayment=total_repayment,
                balance_outstanding=principal_amount,
                status='PENDING_DISBURSEMENT',
                application_date=application.created_at,
                approval_date=timezone.now(),
                expected_disbursement_date=timezone.now() + timezone.timedelta(days=1)
            )
            
            # Update application status
            application.agreement_accepted = True
            application.acceptance_method = acceptance_method
            application.acceptance_date = timezone.now()
            application.save()
            
            # Send confirmation notifications
            try:
                notification_service = NotificationService(application)
                notification_service.send_loan_creation_notification()
                print(f"[LOAN CREATION] Notifications sent for loan {loan.id}")
            except Exception as e:
                print(f"[LOAN CREATION] Failed to send notifications: {str(e)}")
            
            print(f"[LOAN CREATION] Loan {loan.id} created successfully from application {application.id}")
            
            return True, loan, f"Loan {loan.id} created successfully"
            
        except Exception as e:
            print(f"[LOAN CREATION] Error creating loan: {str(e)}")
            return False, None, f"Error creating loan: {str(e)}"
    
    @staticmethod
    def create_loan_from_online_application(application, acceptance_method='OTP'):
        """
        Create a loan from an accepted online loan application
        
        Args:
            application: OnlineLoanApplication object
            acceptance_method: 'OTP' or 'SIGNATURE'
            
        Returns:
            tuple: (success: bool, loan: Loan or None, message: str)
        """
        try:
            # For online applications, we need to create a LoanApplication first
            from apps.customers.models import Customer
            
            # Find or create user first
            from django.contrib.auth.models import User
            username = f"{application.first_name.lower()}.{application.last_name.lower()}.{application.id}"
            
            user, user_created = User.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': application.first_name,
                    'last_name': application.last_name,
                    'email': application.emailaddress,
                    'is_active': True
                }
            )
            
            # Find or create customer
            customer, created = Customer.objects.get_or_create(
                user=user,
                defaults={
                    'first_name': application.first_name,
                    'last_name': application.last_name,
                    'south_african_id': application.id_number,
                    'email_address': application.emailaddress,
                    'contact_number': application.cellphone_number,
                    'monthly_income': application.net_pay,
                    'employment_status': 'EMPLOYED',
                    'fica_verified': True,  # Assume verified for online applications
                    'physical_address': application.address_street or 'Address not provided',
                    'city': application.address_town or 'City not provided',
                    'postal_code': application.address_postcode or '0000',
                    'province': 'Gauteng',  # Default province
                    'date_of_birth': '1990-01-01',  # Default date of birth
                    'occupation': 'Not specified',  # Default occupation
                    'gender': 'M',  # Default gender
                    'bank_name': application.bank_name or 'N/A',
                    'bank_account_number': application.bank_account_number or 'N/A',
                    'bank_account_type': application.bank_account_type or 'CHEQUE',
                    'bank_branch_code': application.bank_branch_code or 'N/A'
                }
            )
            
            # If customer already exists, update bank details from application
            if not created:
                if application.bank_name:
                    customer.bank_name = application.bank_name
                if application.bank_account_number:
                    customer.bank_account_number = application.bank_account_number
                if application.bank_account_type:
                    customer.bank_account_type = application.bank_account_type
                if application.bank_branch_code:
                    customer.bank_branch_code = application.bank_branch_code
                customer.save()
            
            # Get default loan product (you might want to make this configurable)
            loan_product = LoanProduct.objects.first()
            if not loan_product:
                return False, None, "No loan product available"
            
            # Create LoanApplication
            loan_app = LoanApplication.objects.create(
                customer=customer,
                loan_product=loan_product,
                requested_amount=application.required_loan,
                requested_term_months=application.Loan_period,
                purpose="Online loan application",
                status='APPROVED',
                approved_amount=application.required_loan,
                approved_term_months=application.Loan_period,
                approved_interest_rate=loan_product.interest_rate,
                credit_score_check=True,
                affordability_check=True,
                fica_check=True,
                employment_check=True,
                agreement_accepted=True,
                acceptance_method=acceptance_method,
                acceptance_date=timezone.now()
            )
            
            # Create the loan
            principal_amount = application.required_loan
            term_months = application.Loan_period
            interest_rate = loan_product.interest_rate
            
            # Calculate monthly payment
            monthly_payment = loan_product.calculate_monthly_payment(principal_amount, term_months)
            total_repayment = monthly_payment * term_months
            
            loan = Loan.objects.create(
                loan_application=loan_app,
                customer=customer,
                loan_product=loan_product,
                south_african_id=str(application.id_number) if application.id_number else None,
                principal_amount=principal_amount,
                term_months=term_months,
                interest_rate=interest_rate,
                monthly_payment=monthly_payment,
                total_repayment=total_repayment,
                balance_outstanding=principal_amount,
                status='PENDING_DISBURSEMENT',
                approval_date=timezone.now()
            )
            
            # Update online application
            application.agreement_accepted = True
            application.acceptance_method = acceptance_method
            application.acceptance_date = timezone.now()
            application.save()
            
            # Send notifications
            try:
                notification_service = NotificationService(application)
                notification_service.send_loan_creation_notification()
                print(f"[LOAN CREATION] Notifications sent for online loan {loan.id}")
            except Exception as e:
                print(f"[LOAN CREATION] Failed to send notifications: {str(e)}")
            
            print(f"[LOAN CREATION] Loan {loan.id} created successfully from online application {application.id}")
            
            return True, loan, f"Loan {loan.id} created successfully"
            
        except Exception as e:
            print(f"[LOAN CREATION] Error creating loan from online application: {str(e)}")
            return False, None, f"Error creating loan: {str(e)}"
