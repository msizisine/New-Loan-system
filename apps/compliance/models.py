from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
from datetime import date, timedelta
from apps.customers.models import Customer
from apps.loans.models import Loan, LoanApplication


class NCRRegistration(models.Model):
    """NCR (National Credit Regulator) registration details"""
    registration_number = models.CharField(max_length=50, unique=True)
    company_name = models.CharField(max_length=200)
    trading_name = models.CharField(max_length=200)
    registration_date = models.DateField()
    expiry_date = models.DateField()
    
    # Contact details
    physical_address = models.TextField()
    postal_address = models.TextField()
    contact_number = models.CharField(max_length=20)
    email_address = models.EmailField()
    
    # Compliance officer
    compliance_officer_name = models.CharField(max_length=200)
    compliance_officer_email = models.EmailField()
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ncr_registrations'
        verbose_name = 'NCR Registration'
        verbose_name_plural = 'NCR Registrations'
    
    def __str__(self):
        return f"{self.company_name} - {self.registration_number}"
    
    def is_current(self):
        """Check if registration is current"""
        return date.today() <= self.expiry_date


class ComplianceReport(models.Model):
    """NCR compliance reports"""
    REPORT_TYPES = [
        ('NCR_FORM_39', 'NCR Form 39 - Statistical Returns'),
        ('ANNUAL_COMPLIANCE', 'Annual Compliance Report'),
        ('FINANCIAL_OPERATIONAL', 'Annual Financial and Operational Return'),
        ('CREDIT_BUREAU', 'Credit Bureau Data Load'),
        ('FIC_CTR', 'FIC Cash Threshold Report'),
        ('FIC_STR', 'FIC Suspicious Transaction Report'),
        ('FIC_TPR', 'FIC Terrorist Property Report'),
        ('QUARTERLY', 'Quarterly Report'),
        ('ANNUAL', 'Annual Report'),
        ('ADHOC', 'Ad-hoc Report'),
    ]

    report_type = models.CharField(max_length=30, choices=REPORT_TYPES)
    period_start = models.DateField()
    period_end = models.DateField()
    
    # Deadline tracking
    submission_deadline = models.DateField(null=True, blank=True, help_text="Submission deadline based on report type")
    days_until_deadline = models.PositiveIntegerField(null=True, blank=True, help_text="Days remaining until deadline")
    is_overdue = models.BooleanField(default=False, help_text="Whether the report is overdue")

    # Registration Information (NCR Section 1)
    ncr_registration = models.ForeignKey(NCRRegistration, on_delete=models.PROTECT, null=True, blank=True)

    # Credit Agreement Statistics (NCR Section 2)
    total_applications = models.PositiveIntegerField(default=0)
    approved_loans = models.PositiveIntegerField(default=0)
    rejected_loans = models.PositiveIntegerField(default=0)
    total_disbursed = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_repayments = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    terminated_agreements = models.PositiveIntegerField(default=0)
    new_agreements_period = models.PositiveIntegerField(default=0)

    # Portfolio Statistics (NCR Section 3)
    active_loans = models.PositiveIntegerField(default=0)
    loans_in_arrears = models.PositiveIntegerField(default=0)
    written_off_loans = models.PositiveIntegerField(default=0)
    arrears_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    total_portfolio_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Arrears by Aging Buckets (NCR Section 4)
    arrears_0_30_days = models.PositiveIntegerField(default=0)
    arrears_31_60_days = models.PositiveIntegerField(default=0)
    arrears_61_90_days = models.PositiveIntegerField(default=0)
    arrears_over_90_days = models.PositiveIntegerField(default=0)

    # Interest Rate Compliance (NCR Section 5)
    average_interest_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    maximum_interest_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    interest_rate_violations = models.PositiveIntegerField(default=0)
    interest_violations_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # FICA Compliance (NCR Section 6)
    fica_compliance_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    fica_verified_customers = models.PositiveIntegerField(default=0)
    fica_pending_customers = models.PositiveIntegerField(default=0)

    # Complaints Handling (NCR Section 7)
    total_complaints = models.PositiveIntegerField(default=0)
    complaints_resolved = models.PositiveIntegerField(default=0)
    complaints_outstanding = models.PositiveIntegerField(default=0)
    complaints_within_timeline = models.PositiveIntegerField(default=0)

    # Staff Training (NCR Section 8)
    staff_trained_count = models.PositiveIntegerField(default=0)
    total_staff_count = models.PositiveIntegerField(default=0)
    training_hours_completed = models.PositiveIntegerField(default=0)

    # Risk Management (NCR Section 9)
    risk_assessment_conducted = models.BooleanField(default=False)
    risk_mitigation_strategies = models.TextField(blank=True)

    # Auditor Assurance (NCR Section 10)
    auditor_name = models.CharField(max_length=200, blank=True)
    auditor_firm = models.CharField(max_length=200, blank=True)
    auditor_report_date = models.DateField(null=True, blank=True)
    auditor_assurance_type = models.CharField(
        max_length=50,
        choices=[
            ('NONE', 'No Assurance'),
            ('REVIEW', 'Review Engagement'),
            ('AUDIT', 'Audit Engagement'),
        ],
        default='NONE'
    )
    auditor_findings = models.TextField(blank=True)

    # NCR Form 39 - Section 9.1: Value and volume according to term (Short Term)
    st_term_lt_1_month_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_term_lt_1_month_count = models.PositiveIntegerField(default=0)
    st_term_1_month_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_term_1_month_count = models.PositiveIntegerField(default=0)
    st_term_2_3_months_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_term_2_3_months_count = models.PositiveIntegerField(default=0)
    st_term_4_5_months_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_term_4_5_months_count = models.PositiveIntegerField(default=0)
    st_term_6_months_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_term_6_months_count = models.PositiveIntegerField(default=0)
    st_term_total_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_term_total_count = models.PositiveIntegerField(default=0)

    # NCR Form 39 - Section 9.2: Value and volume according to size bands
    st_size_0_1000_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_size_0_1000_count = models.PositiveIntegerField(default=0)
    st_size_1001_2000_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_size_1001_2000_count = models.PositiveIntegerField(default=0)
    st_size_2001_3000_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_size_2001_3000_count = models.PositiveIntegerField(default=0)
    st_size_3001_5000_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_size_3001_5000_count = models.PositiveIntegerField(default=0)
    st_size_5001_7000_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_size_5001_7000_count = models.PositiveIntegerField(default=0)
    st_size_over_7000_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_size_over_7000_count = models.PositiveIntegerField(default=0)
    st_size_average_term = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # NCR Form 39 - Section 9.3: Gender, Low income, HDP, Low density areas
    st_hdp_applications_count = models.PositiveIntegerField(default=0)
    st_hdp_applications_rejected_count = models.PositiveIntegerField(default=0)
    st_hdp_agreements_count = models.PositiveIntegerField(default=0)
    st_hdp_agreements_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_low_income_agreements_count = models.PositiveIntegerField(default=0)
    st_low_income_agreements_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_women_agreements_count = models.PositiveIntegerField(default=0)
    st_women_agreements_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_juristic_agreements_count = models.PositiveIntegerField(default=0)
    st_juristic_agreements_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_rural_agreements_count = models.PositiveIntegerField(default=0)
    st_rural_agreements_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # NCR Form 39 - Section 9.4: Income categories
    st_income_0_3500_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_income_0_3500_count = models.PositiveIntegerField(default=0)
    st_income_3501_5500_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_income_3501_5500_count = models.PositiveIntegerField(default=0)
    st_income_5501_7500_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_income_5501_7500_count = models.PositiveIntegerField(default=0)
    st_income_7501_10000_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_income_7501_10000_count = models.PositiveIntegerField(default=0)
    st_income_10001_15000_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_income_10001_15000_count = models.PositiveIntegerField(default=0)
    st_income_over_15000_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_income_over_15000_count = models.PositiveIntegerField(default=0)

    # NCR Form 39 - Section 9.5: Purpose of credit
    st_purpose_housing_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_purpose_housing_count = models.PositiveIntegerField(default=0)
    st_purpose_furniture_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_purpose_furniture_count = models.PositiveIntegerField(default=0)
    st_purpose_business_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_purpose_business_count = models.PositiveIntegerField(default=0)
    st_purpose_education_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_purpose_education_count = models.PositiveIntegerField(default=0)
    st_purpose_debt_consolidation_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_purpose_debt_consolidation_count = models.PositiveIntegerField(default=0)
    st_purpose_service_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_purpose_service_count = models.PositiveIntegerField(default=0)
    st_purpose_other_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_purpose_other_count = models.PositiveIntegerField(default=0)

    # NCR Form 39 - Section 7.5.2: Emergency loans analysis
    st_emergency_funeral_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_emergency_funeral_count = models.PositiveIntegerField(default=0)
    st_emergency_medical_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_emergency_medical_count = models.PositiveIntegerField(default=0)
    st_emergency_income_loss_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_emergency_income_loss_count = models.PositiveIntegerField(default=0)
    st_emergency_loss_theft_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_emergency_loss_theft_count = models.PositiveIntegerField(default=0)
    st_emergency_other_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_emergency_other_count = models.PositiveIntegerField(default=0)
    st_emergency_total_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    st_emergency_total_count = models.PositiveIntegerField(default=0)

    # NCR Form 39 - Section 10: Summary of Debtors Book
    debtors_gross_value_pre_nca = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    debtors_gross_value_nca = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    debtors_provision_doubtful = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    debtors_net_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    debtors_accounts_count = models.PositiveIntegerField(default=0)
    debtors_writeoffs_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    debtors_writeoffs_count = models.PositiveIntegerField(default=0)

    # NCR Form 39 - Age Analysis of Debtors Book
    age_analysis_current_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    age_analysis_current_count = models.PositiveIntegerField(default=0)
    age_analysis_30_days_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    age_analysis_30_days_count = models.PositiveIntegerField(default=0)
    age_analysis_31_60_days_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    age_analysis_31_60_days_count = models.PositiveIntegerField(default=0)
    age_analysis_61_90_days_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    age_analysis_61_90_days_count = models.PositiveIntegerField(default=0)
    age_analysis_91_120_days_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    age_analysis_91_120_days_count = models.PositiveIntegerField(default=0)
    age_analysis_120_plus_days_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    age_analysis_120_plus_days_count = models.PositiveIntegerField(default=0)

    # Report files
    report_file = models.FileField(upload_to='compliance_reports/%Y/%m/', blank=True)
    supporting_documents = models.FileField(upload_to='compliance_docs/%Y/%m/', blank=True)

    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('DRAFT', 'Draft'),
            ('SUBMITTED', 'Submitted'),
            ('APPROVED', 'Approved'),
            ('REJECTED', 'Rejected'),
        ],
        default='DRAFT'
    )

    # Dates and staff
    generated_date = models.DateTimeField(auto_now_add=True)
    submitted_date = models.DateTimeField(null=True, blank=True)
    submitted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        db_table = 'compliance_reports'
        verbose_name = 'Compliance Report'
        verbose_name_plural = 'Compliance Reports'
        ordering = ['-generated_date']
    
    def __str__(self):
        return f"{self.get_report_type_display()} - {self.period_start} to {self.period_end}"
    
    def calculate_deadline(self):
        """Calculate submission deadline based on report type"""
        from datetime import timedelta
        
        if self.report_type in ['NCR_FORM_39', 'QUARTERLY']:
            # 30 days after quarter end
            self.submission_deadline = self.period_end + timedelta(days=30)
        elif self.report_type in ['ANNUAL_COMPLIANCE', 'ANNUAL', 'FINANCIAL_OPERATIONAL']:
            # 6 months after financial year-end (assuming year-end is Dec 31)
            self.submission_deadline = self.period_end + timedelta(days=180)
        elif self.report_type in ['CREDIT_BUREAU']:
            # Monthly - 7 days after month end
            self.submission_deadline = self.period_end + timedelta(days=7)
        elif self.report_type in ['FIC_CTR', 'FIC_STR', 'FIC_TPR']:
            # FIC reports - within 2 days of transaction or immediately for TPR
            self.submission_deadline = self.period_end + timedelta(days=2)
        
        # Calculate days until deadline
        if self.submission_deadline:
            today = date.today()
            self.days_until_deadline = (self.submission_deadline - today).days
            self.is_overdue = self.days_until_deadline < 0
        
        self.save()
    
    def save(self, *args, **kwargs):
        """Override save to automatically generate report data if not already generated"""
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        # Auto-generate report data for new reports or if period changed
        if is_new or (self.period_start and self.period_end and 
                      (self.total_applications is None or self.total_applications == 0)):
            self.generate_report_data()
    
    def generate_report_data(self):
        """Generate report data from loan and customer data"""
        from apps.loans.models import LoanApplication, Loan
        from apps.customers.models import Customer
        from datetime import timedelta

        # Calculate statistics for the period - if period not set, use all data
        if self.period_start and self.period_end:
            applications = LoanApplication.objects.filter(
                created_at__date__gte=self.period_start,
                created_at__date__lte=self.period_end
            )
        else:
            applications = LoanApplication.objects.all()

        self.total_applications = applications.count()
        self.approved_loans = applications.filter(status='APPROVED').count()
        self.rejected_loans = applications.filter(status='REJECTED').count()

        # Calculate disbursed amount
        if self.period_start and self.period_end:
            loans_disbursed = Loan.objects.filter(
                disbursement_date__date__gte=self.period_start,
                disbursement_date__date__lte=self.period_end
            )
        else:
            loans_disbursed = Loan.objects.filter(amount_disbursed__gt=0)
        
        self.total_disbursed = sum(loan.amount_disbursed for loan in loans_disbursed if loan.amount_disbursed)
        self.new_agreements_period = self.approved_loans

        # Calculate terminated agreements (paid off or closed)
        if self.period_start and self.period_end:
            loans_terminated = Loan.objects.filter(
                maturity_date__gte=self.period_start,
                maturity_date__lte=self.period_end,
                status__in=['PAID', 'CLOSED']
            )
        else:
            loans_terminated = Loan.objects.filter(status__in=['PAID', 'CLOSED'])
        self.terminated_agreements = loans_terminated.count()

        # Calculate portfolio statistics (always use current portfolio)
        active_loans = Loan.objects.filter(status='ACTIVE')
        self.active_loans = active_loans.count()
        self.total_portfolio_value = sum(loan.balance_outstanding for loan in active_loans if loan.balance_outstanding)

        loans_in_arrears = Loan.objects.filter(status='ARREARS')
        self.loans_in_arrears = loans_in_arrears.count()

        written_off = Loan.objects.filter(status='WRITTEN_OFF')
        self.written_off_loans = written_off.count()

        if self.active_loans > 0:
            self.arrears_percentage = (self.loans_in_arrears / self.active_loans) * 100

        # Calculate arrears by aging buckets
        today = timezone.now().date()
        arrears_30 = 0
        arrears_60 = 0
        arrears_90 = 0
        arrears_over_90 = 0

        for loan in loans_in_arrears:
            if loan.last_payment_date:
                days_in_arrears = (today - loan.last_payment_date).days
                if days_in_arrears <= 30:
                    arrears_30 += 1
                elif days_in_arrears <= 60:
                    arrears_60 += 1
                elif days_in_arrears <= 90:
                    arrears_90 += 1
                else:
                    arrears_over_90 += 1

        self.arrears_0_30_days = arrears_30
        self.arrears_31_60_days = arrears_60
        self.arrears_61_90_days = arrears_90
        self.arrears_over_90_days = arrears_over_90

        # Calculate interest rate compliance based on active loans within the period
        max_rate = Decimal('32.5')  # NCR maximum for micro-loans
        if self.period_start and self.period_end:
            active_loans = Loan.objects.filter(
                status='ACTIVE',
                disbursement_date__date__gte=self.period_start,
                disbursement_date__date__lte=self.period_end
            )
        else:
            active_loans = Loan.objects.filter(status='ACTIVE')
        
        interest_rates = [loan.interest_rate for loan in active_loans if loan.interest_rate]

        if interest_rates:
            self.average_interest_rate = sum(interest_rates) / len(interest_rates)
            self.maximum_interest_rate = max(interest_rates)

            # Check for violations
            violating_loans = [loan for loan in active_loans if loan.interest_rate and loan.interest_rate > max_rate]
            self.interest_rate_violations = len(violating_loans)
            self.interest_violations_amount = sum(
                (loan.interest_rate - max_rate) * loan.amount_disbursed / 100
                for loan in violating_loans
                if loan.amount_disbursed
            )
        else:
            self.average_interest_rate = Decimal('0')
            self.maximum_interest_rate = Decimal('0')
            self.interest_rate_violations = 0
            self.interest_violations_amount = Decimal('0')

        # Calculate FICA compliance based on approved applications
        if self.period_start and self.period_end:
            approved_apps = LoanApplication.objects.filter(
                status='APPROVED',
                created_at__date__gte=self.period_start,
                created_at__date__lte=self.period_end
            )
        else:
            approved_apps = LoanApplication.objects.filter(status='APPROVED')
        
        fica_verified = approved_apps.filter(fica_check=True).count()
        fica_pending = approved_apps.filter(fica_check=False).count()
        self.fica_verified_customers = fica_verified
        self.fica_pending_customers = fica_pending

        if approved_apps.count() > 0:
            self.fica_compliance_rate = (fica_verified / approved_apps.count()) * 100
        else:
            self.fica_compliance_rate = Decimal('0')

        # Calculate total repayments
        from apps.payments.models import Payment
        if self.period_start and self.period_end:
            repayments = Payment.objects.filter(
                payment_date__date__gte=self.period_start,
                payment_date__date__lte=self.period_end,
                status='COMPLETED'
            )
        else:
            repayments = Payment.objects.filter(status='COMPLETED')
        self.total_repayments = sum(payment.amount for payment in repayments if payment.amount)

        # Default values for fields that need manual input
        # Complaints, staff training, risk management, and auditor assurance
        # are typically manually entered or require additional models
        self.total_complaints = 0
        self.complaints_resolved = 0
        self.complaints_outstanding = 0
        self.complaints_within_timeline = 0
        self.staff_trained_count = 0
        self.total_staff_count = 0
        self.training_hours_completed = 0
        self.risk_assessment_conducted = False
        self.risk_mitigation_strategies = ''

        # NCR Form 39 - Section 9.1: Value and volume according to term (Short Term)
        # Calculate based on loan term in months
        st_term_lt_1_month_value = Decimal('0')
        st_term_lt_1_month_count = 0
        st_term_1_month_value = Decimal('0')
        st_term_1_month_count = 0
        st_term_2_3_months_value = Decimal('0')
        st_term_2_3_months_count = 0
        st_term_4_5_months_value = Decimal('0')
        st_term_4_5_months_count = 0
        st_term_6_months_value = Decimal('0')
        st_term_6_months_count = 0

        if self.period_start and self.period_end:
            period_loans = Loan.objects.filter(
                disbursement_date__date__gte=self.period_start,
                disbursement_date__date__lte=self.period_end
            )
        else:
            period_loans = Loan.objects.filter(amount_disbursed__gt=0)

        for loan in period_loans:
            if loan.amount_disbursed:
                # Calculate term in months based on loan term
                term_months = 0
                if hasattr(loan, 'loan_term_months') and loan.loan_term_months:
                    term_months = loan.loan_term_months
                elif hasattr(loan, 'term') and loan.term:
                    term_months = loan.term
                else:
                    # Default to 6 months if term not specified
                    term_months = 6

                if term_months < 1:
                    st_term_lt_1_month_value += loan.amount_disbursed
                    st_term_lt_1_month_count += 1
                elif term_months == 1:
                    st_term_1_month_value += loan.amount_disbursed
                    st_term_1_month_count += 1
                elif 2 <= term_months <= 3:
                    st_term_2_3_months_value += loan.amount_disbursed
                    st_term_2_3_months_count += 1
                elif 4 <= term_months <= 5:
                    st_term_4_5_months_value += loan.amount_disbursed
                    st_term_4_5_months_count += 1
                elif term_months == 6:
                    st_term_6_months_value += loan.amount_disbursed
                    st_term_6_months_count += 1

        self.st_term_lt_1_month_value = st_term_lt_1_month_value
        self.st_term_lt_1_month_count = st_term_lt_1_month_count
        self.st_term_1_month_value = st_term_1_month_value
        self.st_term_1_month_count = st_term_1_month_count
        self.st_term_2_3_months_value = st_term_2_3_months_value
        self.st_term_2_3_months_count = st_term_2_3_months_count
        self.st_term_4_5_months_value = st_term_4_5_months_value
        self.st_term_4_5_months_count = st_term_4_5_months_count
        self.st_term_6_months_value = st_term_6_months_value
        self.st_term_6_months_count = st_term_6_months_count
        self.st_term_total_value = (st_term_lt_1_month_value + st_term_1_month_value + 
                                     st_term_2_3_months_value + st_term_4_5_months_value + 
                                     st_term_6_months_value)
        self.st_term_total_count = (st_term_lt_1_month_count + st_term_1_month_count + 
                                    st_term_2_3_months_count + st_term_4_5_months_count + 
                                    st_term_6_months_count)

        # NCR Form 39 - Section 9.2: Value and volume according to size bands
        st_size_0_1000_value = Decimal('0')
        st_size_0_1000_count = 0
        st_size_1001_2000_value = Decimal('0')
        st_size_1001_2000_count = 0
        st_size_2001_3000_value = Decimal('0')
        st_size_2001_3000_count = 0
        st_size_3001_5000_value = Decimal('0')
        st_size_3001_5000_count = 0
        st_size_5001_7000_value = Decimal('0')
        st_size_5001_7000_count = 0
        st_size_over_7000_value = Decimal('0')
        st_size_over_7000_count = 0
        total_term = 0

        for loan in period_loans:
            if loan.amount_disbursed:
                amount = float(loan.amount_disbursed)
                if amount <= 1000:
                    st_size_0_1000_value += loan.amount_disbursed
                    st_size_0_1000_count += 1
                elif 1001 <= amount <= 2000:
                    st_size_1001_2000_value += loan.amount_disbursed
                    st_size_1001_2000_count += 1
                elif 2001 <= amount <= 3000:
                    st_size_2001_3000_value += loan.amount_disbursed
                    st_size_2001_3000_count += 1
                elif 3001 <= amount <= 5000:
                    st_size_3001_5000_value += loan.amount_disbursed
                    st_size_3001_5000_count += 1
                elif 5001 <= amount <= 7000:
                    st_size_5001_7000_value += loan.amount_disbursed
                    st_size_5001_7000_count += 1
                else:
                    st_size_over_7000_value += loan.amount_disbursed
                    st_size_over_7000_count += 1
                
                # Accumulate term for average calculation
                term_months = 0
                if hasattr(loan, 'loan_term_months') and loan.loan_term_months:
                    term_months = loan.loan_term_months
                elif hasattr(loan, 'term') and loan.term:
                    term_months = loan.term
                else:
                    term_months = 6
                total_term += term_months

        self.st_size_0_1000_value = st_size_0_1000_value
        self.st_size_0_1000_count = st_size_0_1000_count
        self.st_size_1001_2000_value = st_size_1001_2000_value
        self.st_size_1001_2000_count = st_size_1001_2000_count
        self.st_size_2001_3000_value = st_size_2001_3000_value
        self.st_size_2001_3000_count = st_size_2001_3000_count
        self.st_size_3001_5000_value = st_size_3001_5000_value
        self.st_size_3001_5000_count = st_size_3001_5000_count
        self.st_size_5001_7000_value = st_size_5001_7000_value
        self.st_size_5001_7000_count = st_size_5001_7000_count
        self.st_size_over_7000_value = st_size_over_7000_value
        self.st_size_over_7000_count = st_size_over_7000_count
        
        # Calculate average term
        total_loans = st_size_0_1000_count + st_size_1001_2000_count + st_size_2001_3000_count + \
                     st_size_3001_5000_count + st_size_5001_7000_count + st_size_over_7000_count
        if total_loans > 0:
            self.st_size_average_term = Decimal(str(total_term / total_loans))
        else:
            self.st_size_average_term = Decimal('0')

        # NCR Form 39 - Section 9.3, 9.4, 9.5, 7.5.2: Demographics, Income, Purpose, Emergency
        # These require customer demographic data and loan purpose classification
        # For now, set to 0 as these need additional fields in Customer and Loan models
        self.st_hdp_applications_count = 0
        self.st_hdp_applications_rejected_count = 0
        self.st_hdp_agreements_count = 0
        self.st_hdp_agreements_value = Decimal('0')
        self.st_low_income_agreements_count = 0
        self.st_low_income_agreements_value = Decimal('0')
        self.st_women_agreements_count = 0
        self.st_women_agreements_value = Decimal('0')
        self.st_juristic_agreements_count = 0
        self.st_juristic_agreements_value = Decimal('0')
        self.st_rural_agreements_count = 0
        self.st_rural_agreements_value = Decimal('0')

        self.st_income_0_3500_value = Decimal('0')
        self.st_income_0_3500_count = 0
        self.st_income_3501_5500_value = Decimal('0')
        self.st_income_3501_5500_count = 0
        self.st_income_5501_7500_value = Decimal('0')
        self.st_income_5501_7500_count = 0
        self.st_income_7501_10000_value = Decimal('0')
        self.st_income_7501_10000_count = 0
        self.st_income_10001_15000_value = Decimal('0')
        self.st_income_10001_15000_count = 0
        self.st_income_over_15000_value = Decimal('0')
        self.st_income_over_15000_count = 0

        self.st_purpose_housing_value = Decimal('0')
        self.st_purpose_housing_count = 0
        self.st_purpose_furniture_value = Decimal('0')
        self.st_purpose_furniture_count = 0
        self.st_purpose_business_value = Decimal('0')
        self.st_purpose_business_count = 0
        self.st_purpose_education_value = Decimal('0')
        self.st_purpose_education_count = 0
        self.st_purpose_debt_consolidation_value = Decimal('0')
        self.st_purpose_debt_consolidation_count = 0
        self.st_purpose_service_value = Decimal('0')
        self.st_purpose_service_count = 0
        self.st_purpose_other_value = Decimal('0')
        self.st_purpose_other_count = 0

        self.st_emergency_funeral_value = Decimal('0')
        self.st_emergency_funeral_count = 0
        self.st_emergency_medical_value = Decimal('0')
        self.st_emergency_medical_count = 0
        self.st_emergency_income_loss_value = Decimal('0')
        self.st_emergency_income_loss_count = 0
        self.st_emergency_loss_theft_value = Decimal('0')
        self.st_emergency_loss_theft_count = 0
        self.st_emergency_other_value = Decimal('0')
        self.st_emergency_other_count = 0
        self.st_emergency_total_value = Decimal('0')
        self.st_emergency_total_count = 0

        # NCR Form 39 - Section 10: Summary of Debtors Book
        self.debtors_gross_value_pre_nca = Decimal('0')  # Pre-NCA book not applicable
        self.debtors_gross_value_nca = self.total_portfolio_value
        self.debtors_provision_doubtful = Decimal('0')  # Need provision calculation
        self.debtors_net_value = self.total_portfolio_value  # Net value until provision added
        self.debtors_accounts_count = self.active_loans
        self.debtors_writeoffs_value = Decimal('0')
        self.debtors_writeoffs_count = 0

        # NCR Form 39 - Age Analysis of Debtors Book
        self.age_analysis_current_value = Decimal('0')
        self.age_analysis_current_count = 0
        self.age_analysis_30_days_value = Decimal('0')
        self.age_analysis_30_days_count = 0
        self.age_analysis_31_60_days_value = Decimal('0')
        self.age_analysis_31_60_days_count = 0
        self.age_analysis_61_90_days_value = Decimal('0')
        self.age_analysis_61_90_days_count = 0
        self.age_analysis_91_120_days_value = Decimal('0')
        self.age_analysis_91_120_days_count = 0
        self.age_analysis_120_plus_days_value = Decimal('0')
        self.age_analysis_120_plus_days_count = 0

        # Calculate age analysis based on last payment date
        today = timezone.now().date()
        for loan in active_loans:
            if loan.balance_outstanding and loan.balance_outstanding > 0:
                if loan.last_payment_date:
                    days_since_payment = (today - loan.last_payment_date).days
                    if days_since_payment <= 30:
                        self.age_analysis_current_value += loan.balance_outstanding
                        self.age_analysis_current_count += 1
                    elif 31 <= days_since_payment <= 60:
                        self.age_analysis_30_days_value += loan.balance_outstanding
                        self.age_analysis_30_days_count += 1
                    elif 61 <= days_since_payment <= 90:
                        self.age_analysis_31_60_days_value += loan.balance_outstanding
                        self.age_analysis_31_60_days_count += 1
                    elif 91 <= days_since_payment <= 120:
                        self.age_analysis_61_90_days_value += loan.balance_outstanding
                        self.age_analysis_61_90_days_count += 1
                    else:
                        self.age_analysis_120_plus_days_value += loan.balance_outstanding
                        self.age_analysis_120_plus_days_count += 1
                else:
                    # No payment date - assume current
                    self.age_analysis_current_value += loan.balance_outstanding
                    self.age_analysis_current_count += 1

        self.save()


class AuditLog(models.Model):
    """Audit log for compliance tracking"""
    ACTION_TYPES = [
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('VIEW', 'View'),
        ('APPROVE', 'Approve'),
        ('REJECT', 'Reject'),
        ('DISBURSE', 'Disburse'),
        ('PROCESS_PAYMENT', 'Process Payment'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action_type = models.CharField(max_length=20, choices=ACTION_TYPES)
    model_name = models.CharField(max_length=50)
    object_id = models.PositiveIntegerField()
    object_repr = models.CharField(max_length=200)
    
    # Change details
    old_values = models.JSONField(null=True, blank=True)
    new_values = models.JSONField(null=True, blank=True)
    
    # Context
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'audit_logs'
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['model_name', 'object_id']),
            models.Index(fields=['action_type', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.action_type} - {self.model_name} - {self.timestamp}"


class RegulatoryAlert(models.Model):
    """Alerts for regulatory compliance issues"""
    ALERT_TYPES = [
        ('HIGH_ARREARS', 'High Arrears Rate'),
        ('INTEREST_VIOLATION', 'Interest Rate Violation'),
        ('FICA_NON_COMPLIANCE', 'FICA Non-Compliance'),
        ('LICENSE_EXPIRY', 'License Expiry'),
        ('REPORTING_DELAY', 'Reporting Delay'),
        ('DOCUMENT_MISSING', 'Missing Document'),
    ]
    
    alert_type = models.CharField(max_length=30, choices=ALERT_TYPES)
    severity = models.CharField(
        max_length=10,
        choices=[
            ('LOW', 'Low'),
            ('MEDIUM', 'Medium'),
            ('HIGH', 'High'),
            ('CRITICAL', 'Critical'),
        ],
        default='MEDIUM'
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    
    # Related objects
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, null=True, blank=True)
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, null=True, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('OPEN', 'Open'),
            ('INVESTIGATING', 'Investigating'),
            ('RESOLVED', 'Resolved'),
            ('IGNORED', 'Ignored'),
        ],
        default='OPEN'
    )
    
    # Resolution
    resolution_notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    resolved_date = models.DateTimeField(null=True, blank=True)
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'regulatory_alerts'
        verbose_name = 'Regulatory Alert'
        verbose_name_plural = 'Regulatory Alerts'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_alert_type_display()} - {self.title}"


class DocumentRetention(models.Model):
    """Document retention schedule for compliance"""
    DOCUMENT_TYPES = [
        ('LOAN_AGREEMENT', 'Loan Agreement'),
        ('CUSTOMER_ID', 'Customer ID'),
        ('FICA_DOCS', 'FICA Documents'),
        ('CREDIT_REPORTS', 'Credit Reports'),
        ('PAYMENT_RECORDS', 'Payment Records'),
        ('COMPLIANCE_REPORTS', 'Compliance Reports'),
        ('CORRESPONDENCE', 'Customer Correspondence'),
    ]
    
    document_type = models.CharField(max_length=30, choices=DOCUMENT_TYPES)
    retention_period_years = models.PositiveIntegerField()
    legal_basis = models.TextField()
    
    # Auto-deletion settings
    auto_delete = models.BooleanField(default=False)
    deletion_warning_days = models.PositiveIntegerField(default=30)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'document_retention'
        verbose_name = 'Document Retention'
        verbose_name_plural = 'Document Retention'
        ordering = ['document_type']
    
    def __str__(self):
        return f"{self.get_document_type_display()} - {self.retention_period_years} years"


class ComplianceCheck(models.Model):
    """Automated compliance checks"""
    CHECK_TYPES = [
        ('INTEREST_RATE', 'Interest Rate Check'),
        ('FICA_COMPLIANCE', 'FICA Compliance Check'),
        ('AFFORDABILITY', 'Affordability Check'),
        ('DOCUMENTATION', 'Documentation Check'),
        ('REPORTING_DEADLINE', 'Reporting Deadline Check'),
    ]
    
    check_type = models.CharField(max_length=30, choices=CHECK_TYPES)
    name = models.CharField(max_length=200)
    description = models.TextField()
    
    # Check configuration
    is_active = models.BooleanField(default=True)
    frequency = models.CharField(
        max_length=20,
        choices=[
            ('DAILY', 'Daily'),
            ('WEEKLY', 'Weekly'),
            ('MONTHLY', 'Monthly'),
            ('QUARTERLY', 'Quarterly'),
        ],
        default='DAILY'
    )
    
    # Thresholds
    warning_threshold = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    critical_threshold = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Last run
    last_run_date = models.DateTimeField(null=True, blank=True)
    last_run_result = models.JSONField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'compliance_checks'
        verbose_name = 'Compliance Check'
        verbose_name_plural = 'Compliance Checks'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def run_check(self):
        """Run the compliance check"""
        from apps.loans.models import Loan
        from apps.customers.models import Customer
        
        results = {'passed': True, 'warnings': [], 'errors': [], 'summary': ''}
        
        if self.check_type == 'INTEREST_RATE':
            # Check for interest rate violations
            max_rate = Decimal('32.5')  # NCR maximum for micro-loans
            high_interest_loans = Loan.objects.filter(interest_rate__gt=max_rate)
            
            if high_interest_loans.exists():
                results['passed'] = False
                results['errors'].append(f"Found {high_interest_loans.count()} loans with interest rates above {max_rate}%")
        
        elif self.check_type == 'FICA_COMPLIANCE':
            # Check FICA compliance
            total_customers = Customer.objects.count()
            fica_compliant = Customer.objects.filter(fica_verified=True).count()
            
            if total_customers > 0:
                compliance_rate = (fica_compliant / total_customers) * 100
                if compliance_rate < 95:
                    results['passed'] = False
                    results['warnings'].append(f"FICA compliance rate: {compliance_rate:.1f}%")
        
        # Update last run
        self.last_run_date = timezone.now()
        self.last_run_result = results
        self.save()
        
        return results


class FICReport(models.Model):
    """Financial Intelligence Centre (FIC) Reports"""
    REPORT_TYPES = [
        ('CTR', 'Cash Threshold Report'),
        ('STR', 'Suspicious Transaction Report'),
        ('TPR', 'Terrorist Property Report'),
    ]
    
    report_type = models.CharField(max_length=10, choices=REPORT_TYPES)
    
    # Transaction details
    transaction_date = models.DateTimeField()
    transaction_amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default='ZAR')
    
    # Customer/Account details
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    account_number = models.CharField(max_length=50, blank=True)
    account_holder_name = models.CharField(max_length=200, blank=True)
    
    # Transaction type
    transaction_type = models.CharField(max_length=50, help_text="e.g., Cash Deposit, EFT, Wire Transfer")
    
    # Reporting details
    reporting_date = models.DateTimeField(auto_now_add=True)
    reported_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Suspicion/Reasoning (for STR and TPR)
    suspicious_activity_description = models.TextField(blank=True, help_text="Description of suspicious activity")
    reason_for_suspicion = models.TextField(blank=True, help_text="Reason for suspicion")
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('SUBMITTED', 'Submitted'),
            ('ACKNOWLEDGED', 'Acknowledged'),
            ('REJECTED', 'Rejected'),
        ],
        default='PENDING'
    )
    
    # FIC reference
    fic_reference_number = models.CharField(max_length=50, blank=True)
    
    # Supporting documents
    supporting_documents = models.FileField(upload_to='fic_reports/%Y/%m/', blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'fic_reports'
        verbose_name = 'FIC Report'
        verbose_name_plural = 'FIC Reports'
        ordering = ['-transaction_date']
        indexes = [
            models.Index(fields=['report_type', 'transaction_date']),
            models.Index(fields=['status', 'reporting_date']),
        ]
    
    def __str__(self):
        return f"{self.get_report_type_display()} - {self.transaction_date} - R{self.transaction_amount}"
    
    def calculate_deadline(self):
        """Calculate submission deadline based on report type"""
        from datetime import timedelta
        
        if self.report_type == 'CTR':
            # Cash Threshold Report - within 2 business days
            self.submission_deadline = self.transaction_date + timedelta(days=2)
        elif self.report_type == 'STR':
            # Suspicious Transaction Report - immediately upon suspicion
            self.submission_deadline = self.transaction_date + timedelta(days=1)
        elif self.report_type == 'TPR':
            # Terrorist Property Report - immediately
            self.submission_deadline = self.transaction_date
        
        self.save()
