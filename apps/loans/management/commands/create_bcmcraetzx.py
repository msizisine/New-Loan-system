from django.core.management.base import BaseCommand
from apps.loans.models import LoanApplication, LoanProduct, Loan
from apps.customers.models import Customer
from decimal import Decimal

class Command(BaseCommand):
    help = 'Create loan application BCMCRAETZX and set it to approved (accepted by borrower)'

    def handle(self, *args, **options):
        self.stdout.write('Creating loan application BCMCRAETZX...')
        
        # Get or create loan product
        loan_product = LoanProduct.objects.first()
        if not loan_product:
            loan_product = LoanProduct.objects.create(
                name="Personal Loan",
                description="Standard personal loan product",
                minimum_amount=Decimal('1000.00'),
                maximum_amount=Decimal('50000.00'),
                minimum_term_months=6,
                maximum_term_months=60,
                interest_rate_type='FIXED',
                interest_rate=Decimal('15.00'),
                initiation_fee=Decimal('500.00'),
                service_fee=Decimal('50.00'),
                minimum_credit_score=600,
                minimum_income=Decimal('3000.00'),
                fica_required=True,
                employment_required=True
            )
            self.stdout.write(f'Created loan product: {loan_product.name}')
        
        # Get or create customer
        customer = Customer.objects.first()
        if not customer:
            customer = Customer.objects.create(
                first_name="John",
                last_name="Doe",
                id_number="8001010001088",
                email="john.doe@example.com",
                phone_number="27123456789",
                monthly_income=Decimal('8000.00'),
                credit_score=650,
                fica_verified=True,
                employment_status="EMPLOYED"
            )
            self.stdout.write(f'Created customer: {customer.full_name}')
        
        # Create the loan application (represents BCMCRAETZX)
        application = LoanApplication.objects.create(
            customer=customer,
            loan_product=loan_product,
            requested_amount=Decimal('25000.00'),
            requested_term_months=24,
            purpose="Personal loan for home improvements - BCMCRAETZX",
            credit_score_check=True,
            affordability_check=True,
            fica_check=True,
            employment_check=True,
            status='APPROVED',  # This represents borrower acceptance
            approved_amount=Decimal('25000.00'),
            approved_term_months=24,
            approved_interest_rate=Decimal('15.00')
        )
        
        # Create loan from approved application
        loan = Loan.objects.create(
            loan_application=application,
            customer=customer,
            loan_product=loan_product,
            principal_amount=application.approved_amount,
            interest_rate=application.approved_interest_rate,
            term_months=application.approved_term_months,
            status='PENDING_DISBURSEMENT'
        )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'✅ Successfully created loan application BCMCRAETZX (ID: {application.id})\n'
                f'   Status: {application.status} - ACCEPTED BY BORROWER\n'
                f'   Customer: {application.customer.full_name}\n'
                f'   Amount: R{application.requested_amount}\n'
                f'   Loan ID: {loan.id}'
            )
        )
