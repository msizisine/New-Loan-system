from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Sum, Count
from django.utils import timezone
from .models import PaymentMethod, Disbursement, PaymentSchedule, Payment, Refund
from .models_reminders import PaymentReminder, ReminderTemplate, ReminderConfiguration, ReminderLog, ReminderResponse


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'method_type', 'processing_fee_percentage',
        'processing_fee_fixed', 'is_active'
    ]
    list_filter = ['method_type', 'is_active']
    search_fields = ['name', 'description']


@admin.register(Disbursement)
class DisbursementAdmin(admin.ModelAdmin):
    list_display = [
        'reference_number', 'loan', 'amount', 'net_amount',
        'payment_method', 'status', 'requested_date', 'processed_by'
    ]
    list_filter = [
        'status', 'payment_method', 'requested_date', 'processed_date'
    ]
    search_fields = [
        'reference_number', 'loan__customer__first_name',
        'loan__customer__last_name', 'loan__id'
    ]
    readonly_fields = [
        'reference_number', 'processing_fee', 'net_amount',
        'requested_date', 'processed_date', 'completed_date'
    ]
    
    fieldsets = (
        ('Disbursement Details', {
            'fields': ('loan', 'amount', 'payment_method', 'status')
        }),
        ('Bank Information', {
            'fields': ('bank_name', 'account_number', 'account_holder', 'branch_code')
        }),
        ('Processing', {
            'fields': ('reference_number', 'transaction_id', 'processing_fee', 'net_amount')
        }),
        ('Dates & Staff', {
            'fields': ('requested_date', 'processed_date', 'completed_date', 'processed_by')
        }),
        ('Notes', {
            'fields': ('notes', 'failure_reason')
        }),
    )
    
    actions = ['process_disbursements', 'complete_disbursements']
    
    def process_disbursements(self, request, queryset):
        count = queryset.filter(status='PENDING').update(status='PROCESSING')
        self.message_user(request, f'{count} disbursements marked as processing.')
    process_disbursements.short_description = 'Mark as processing'
    
    def complete_disbursements(self, request, queryset):
        completed = 0
        for disbursement in queryset.filter(status='PROCESSING'):
            disbursement.complete_disbursement()
            completed += 1
        self.message_user(request, f'{completed} disbursements completed.')
    complete_disbursements.short_description = 'Complete disbursements'


@admin.register(PaymentSchedule)
class PaymentScheduleAdmin(admin.ModelAdmin):
    list_display = [
        'loan', 'installment_number', 'due_date', 'amount_due',
        'is_paid', 'paid_date', 'days_late', 'late_fee'
    ]
    list_filter = [
        'is_paid', 'due_date', 'paid_date'
    ]
    search_fields = [
        'loan__customer__first_name', 'loan__customer__last_name',
        'loan__id'
    ]
    readonly_fields = [
        'installment_number', 'principal_amount', 'interest_amount',
        'service_fee', 'created_at'
    ]
    
    actions = ['update_late_fees', 'mark_as_paid']
    
    def update_late_fees(self, request, queryset):
        for schedule in queryset:
            schedule.update_status()
        self.message_user(request, f'Late fees updated for {queryset.count()} schedules.')
    update_late_fees.short_description = 'Update late fees'
    
    def mark_as_paid(self, request, queryset):
        count = queryset.filter(is_paid=False).update(is_paid=True)
        self.message_user(request, f'{count} schedules marked as paid.')
    mark_as_paid.short_description = 'Mark as paid'


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'reference_number', 'loan', 'amount', 'net_amount',
        'payment_method', 'status', 'payment_date'
    ]
    list_filter = [
        'status', 'payment_method', 'payment_date'
    ]
    search_fields = [
        'reference_number', 'loan__customer__first_name',
        'loan__customer__last_name', 'transaction_id'
    ]
    readonly_fields = [
        'reference_number', 'processing_fee', 'net_amount',
        'payment_date', 'processed_date'
    ]
    
    fieldsets = (
        ('Payment Details', {
            'fields': ('loan', 'payment_schedule', 'amount', 'payment_method', 'status')
        }),
        ('Processing', {
            'fields': ('reference_number', 'transaction_id', 'processing_fee', 'net_amount')
        }),
        ('Payer Information', {
            'fields': ('payer_name', 'payer_reference')
        }),
        ('Dates & Staff', {
            'fields': ('payment_date', 'processed_date', 'processed_by')
        }),
        ('Notes', {
            'fields': ('notes', 'failure_reason')
        }),
    )
    
    actions = ['process_payments', 'complete_payments', 'apply_to_loans']
    
    def process_payments(self, request, queryset):
        count = queryset.filter(status='PENDING').update(status='PROCESSING')
        self.message_user(request, f'{count} payments marked as processing.')
    process_payments.short_description = 'Mark as processing'
    
    def complete_payments(self, request, queryset):
        count = queryset.filter(status='PROCESSING').update(status='COMPLETED')
        self.message_user(request, f'{count} payments completed.')
    complete_payments.short_description = 'Complete payments'
    
    def apply_to_loans(self, request, queryset):
        applied = 0
        for payment in queryset.filter(status='COMPLETED'):
            payment.apply_payment()
            applied += 1
        self.message_user(request, f'{applied} payments applied to loans.')
    apply_to_loans.short_description = 'Apply payments to loans'


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = [
        'reference_number', 'payment', 'amount', 'status',
        'requested_date', 'requested_by'
    ]
    list_filter = [
        'status', 'requested_date', 'processed_date'
    ]
    search_fields = [
        'reference_number', 'payment__reference_number',
        'payment__loan__customer__first_name', 'payment__loan__customer__last_name'
    ]
    readonly_fields = [
        'reference_number', 'requested_date', 'processed_date'
    ]
    
    actions = ['process_refunds', 'complete_refunds']
    
    def process_refunds(self, request, queryset):
        count = queryset.filter(status='PENDING').update(status='PROCESSING')
        self.message_user(request, f'{count} refunds marked as processing.')
    process_refunds.short_description = 'Mark as processing'
    
    def complete_refunds(self, request, queryset):
        count = queryset.filter(status='PROCESSING').update(status='COMPLETED')
        self.message_user(request, f'{count} refunds completed.')
    complete_refunds.short_description = 'Complete refunds'


# Payment Reminder Models
@admin.register(PaymentReminder)
class PaymentReminderAdmin(admin.ModelAdmin):
    list_display = [
        'reminder_type', 'customer', 'loan', 'status', 'scheduled_date',
        'due_date', 'amount_due', 'channel', 'sent_at'
    ]
    list_filter = [
        'reminder_type', 'status', 'channel', 'scheduled_date', 'due_date'
    ]
    search_fields = [
        'customer__first_name', 'customer__last_name', 'loan__id',
        'subject', 'message'
    ]
    readonly_fields = [
        'created_at', 'updated_at', 'sent_at', 'delivered_at', 'opened_at', 'clicked_at'
    ]
    date_hierarchy = 'scheduled_date'
    ordering = ['-scheduled_date']
    
    actions = ['mark_as_sent', 'mark_as_delivered', 'retry_failed_reminders']
    
    def mark_as_sent(self, request, queryset):
        count = queryset.filter(status='PENDING').update(
            status='SENT', 
            sent_at=timezone.now()
        )
        self.message_user(request, f'{count} reminders marked as sent.')
    mark_as_sent.short_description = 'Mark as sent'
    
    def mark_as_delivered(self, request, queryset):
        count = queryset.filter(status='SENT').update(
            status='DELIVERED',
            delivered_at=timezone.now()
        )
        self.message_user(request, f'{count} reminders marked as delivered.')
    mark_as_delivered.short_description = 'Mark as delivered'
    
    def retry_failed_reminders(self, request, queryset):
        from .services_reminders import PaymentReminderService
        service = PaymentReminderService()
        retried = 0
        for reminder in queryset.filter(status='FAILED'):
            if service.retry_reminder(reminder):
                retried += 1
        self.message_user(request, f'{retried} reminders retried successfully.')
    retry_failed_reminders.short_description = 'Retry failed reminders'


@admin.register(ReminderTemplate)
class ReminderTemplateAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'reminder_type', 'channel', 'is_active'
    ]
    list_filter = [
        'reminder_type', 'channel', 'is_active'
    ]
    search_fields = ['name', 'subject_template', 'message_template']
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['activate_templates', 'deactivate_templates']
    
    def activate_templates(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f'{count} templates activated.')
    activate_templates.short_description = 'Activate selected templates'
    
    def deactivate_templates(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f'{count} templates deactivated.')
    deactivate_templates.short_description = 'Deactivate selected templates'


@admin.register(ReminderConfiguration)
class ReminderConfigurationAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'is_active', 'send_during_business_hours', 'max_reminders_per_hour',
        'max_retry_attempts', 'created_at'
    ]
    list_filter = [
        'is_active', 'send_during_business_hours', 'created_at'
    ]
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['enable_configuration', 'disable_configuration']
    
    def enable_configuration(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f'{count} configurations enabled.')
    enable_configuration.short_description = 'Enable selected configurations'
    
    def disable_configuration(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f'{count} configurations disabled.')
    disable_configuration.short_description = 'Disable selected configurations'


@admin.register(ReminderLog)
class ReminderLogAdmin(admin.ModelAdmin):
    list_display = [
        'reminder', 'action', 'timestamp'
    ]
    list_filter = [
        'action', 'timestamp'
    ]
    search_fields = [
        'reminder__customer__first_name', 'reminder__customer__last_name',
        'error_message'
    ]
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    
    def has_add_permission(self, request):
        return False  # Logs should be read-only
    
    def has_change_permission(self, request, obj=None):
        return False  # Logs should be read-only


@admin.register(ReminderResponse)
class ReminderResponseAdmin(admin.ModelAdmin):
    list_display = [
        'reminder', 'response_type', 'response_date', 'amount_paid'
    ]
    list_filter = [
        'response_type', 'response_date'
    ]
    search_fields = [
        'reminder__customer__first_name', 'reminder__customer__last_name',
        'notes', 'payment_reference'
    ]
    readonly_fields = ['response_date', 'created_at']
    date_hierarchy = 'response_date'
    ordering = ['-response_date']
