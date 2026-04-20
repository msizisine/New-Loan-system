from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Sum, Count, Avg
from .models import LoanProduct, LoanApplication, Loan, LoanDocument
from .models_charges import ChargeConfiguration


@admin.register(LoanProduct)
class LoanProductAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'minimum_amount', 'maximum_amount', 'interest_rate',
        'minimum_term_months', 'maximum_term_months', 'is_active'
    ]
    list_filter = ['interest_rate_type', 'fica_required', 'employment_required', 'is_active']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'is_active')
        }),
        ('Loan Amount & Terms', {
            'fields': ('minimum_amount', 'maximum_amount', 
                      'minimum_term_months', 'maximum_term_months')
        }),
        ('Interest & Fees', {
            'fields': ('interest_rate_type', 'interest_rate', 
                      'initiation_fee', 'service_fee')
        }),
        ('Requirements', {
            'fields': ('minimum_credit_score', 'minimum_income', 
                      'fica_required', 'employment_required')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(LoanApplication)
class LoanApplicationAdmin(admin.ModelAdmin):
    list_display = [
        'customer', 'requested_amount', 'loan_product', 'status',
        'credit_score_check', 'affordability_check', 'fica_check',
        'created_at', 'reviewed_by'
    ]
    list_filter = [
        'status', 'credit_score_check', 'affordability_check', 
        'fica_check', 'employment_check', 'created_at'
    ]
    search_fields = [
        'customer__first_name', 'customer__last_name', 
        'customer__south_african_id', 'purpose'
    ]
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Application Details', {
            'fields': ('customer', 'loan_product', 'requested_amount', 
                      'requested_term_months', 'purpose')
        }),
        ('Automated Assessment', {
            'fields': ('credit_score_check', 'affordability_check', 
                      'fica_check', 'employment_check')
        }),
        ('Decision', {
            'fields': ('status', 'approved_amount', 'approved_term_months',
                      'approved_interest_rate', 'reviewed_by', 'review_date',
                      'rejection_reason')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['run_automated_assessment', 'approve_applications', 'reject_applications']
    
    def run_automated_assessment(self, request, queryset):
        for application in queryset:
            application.automated_assessment()
        self.message_user(request, f'Automated assessment completed for {queryset.count()} applications.')
    run_automated_assessment.short_description = 'Run automated assessment'
    
    def approve_applications(self, request, queryset):
        count = queryset.filter(status='PENDING').update(status='APPROVED')
        self.message_user(request, f'{count} applications approved.')
    approve_applications.short_description = 'Approve selected applications'
    
    def reject_applications(self, request, queryset):
        count = queryset.filter(status='PENDING').update(status='REJECTED')
        self.message_user(request, f'{count} applications rejected.')
    reject_applications.short_description = 'Reject selected applications'


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'customer', 'principal_amount', 'monthly_payment',
        'status', 'disbursement_date', 'balance_outstanding',
        'days_in_arrears', 'maturity_date'
    ]
    list_filter = [
        'status', 'loan_product', 'disbursement_date', 'maturity_date'
    ]
    search_fields = [
        'customer__first_name', 'customer__last_name',
        'customer__south_african_id', 'id'
    ]
    readonly_fields = [
        'created_at', 'updated_at', 'total_repayment',
        'balance_outstanding', 'days_in_arrears'
    ]
    
    fieldsets = (
        ('Loan Details', {
            'fields': ('loan_application', 'customer', 'loan_product',
                      'principal_amount', 'interest_rate', 'term_months')
        }),
        ('Calculated Amounts', {
            'fields': ('monthly_payment', 'total_repayment', 
                      'initiation_fee', 'monthly_service_fee')
        }),
        ('Status & Dates', {
            'fields': ('status', 'application_date', 'approval_date',
                      'disbursement_date', 'first_payment_date', 'maturity_date')
        }),
        ('Financial Tracking', {
            'fields': ('amount_disbursed', 'total_paid', 'balance_outstanding',
                      'days_in_arrears', 'last_payment_date')
        }),
        ('Staff', {
            'fields': ('approved_by', 'disbursed_by')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['update_loan_status', 'generate_payment_schedules']
    
    def update_loan_status(self, request, queryset):
        for loan in queryset:
            loan.update_status()
        self.message_user(request, f'Status updated for {queryset.count()} loans.')
    update_loan_status.short_description = 'Update loan status'
    
    def generate_payment_schedules(self, request, queryset):
        from apps.payments.models import PaymentSchedule
        created = 0
        for loan in queryset:
            if not loan.payment_schedules.exists():
                for i in range(1, loan.term_months + 1):
                    due_date = loan.first_payment_date + timedelta(days=(i-1)*30)
                    PaymentSchedule.objects.create(
                        loan=loan,
                        installment_number=i,
                        due_date=due_date,
                        amount_due=loan.monthly_payment,
                        principal_amount=loan.principal_amount / loan.term_months,
                        interest_amount=loan.monthly_payment - (loan.principal_amount / loan.term_months),
                        service_fee=loan.monthly_service_fee
                    )
                created += 1
        self.message_user(request, f'Payment schedules generated for {created} loans.')
    generate_payment_schedules.short_description = 'Generate payment schedules'


@admin.register(LoanDocument)
class LoanDocumentAdmin(admin.ModelAdmin):
    list_display = [
        'loan', 'document_type', 'description', 'uploaded_at', 'uploaded_by'
    ]
    list_filter = ['document_type', 'uploaded_at']
    search_fields = [
        'loan__customer__first_name', 'loan__customer__last_name',
        'loan__id', 'description'
    ]
    readonly_fields = ['uploaded_at', 'uploaded_by']


@admin.register(ChargeConfiguration)
class ChargeConfigurationAdmin(admin.ModelAdmin):
    list_display = [
        'config_type', 'value', 'description', 'effective_from', 
        'effective_to', 'applies_to_new_loans', 'applies_to_existing_loans'
    ]
    list_filter = [
        'config_type', 'applies_to_new_loans', 'applies_to_existing_loans',
        'effective_from', 'effective_to'
    ]
    search_fields = ['config_type', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Configuration Details', {
            'fields': ('config_type', 'value', 'description')
        }),
        ('Applicability', {
            'fields': ('applies_to_new_loans', 'applies_to_existing_loans')
        }),
        ('Effective Dates', {
            'fields': ('effective_from', 'effective_to')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
