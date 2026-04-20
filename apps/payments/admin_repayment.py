"""
Admin configuration for repayment capture functionality
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    Payment, PaymentMethod, RepaymentSource, RepaymentBatch, 
    RepaymentImport, APIConnectorLog
)
from apps.loans.models import Loan


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ['name', 'method_type', 'is_active', 'processing_fee_percentage']
    list_filter = ['method_type', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['name']


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'reference_number', 'loan', 'amount', 'payment_method', 
        'status', 'payment_date', 'processed_by'
    ]
    list_filter = ['status', 'payment_method', 'payment_date']
    search_fields = [
        'reference_number', 'loan__customer__full_name', 
        'loan__id', 'transaction_id', 'payer_name'
    ]
    ordering = ['-payment_date']
    raw_id_fields = ['loan']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        # Filter by user's loans/permissions
        return qs.filter(loan__in=request.user.loans.all() if hasattr(request.user, 'loans') else Loan.objects.none())


@admin.register(RepaymentSource)
class RepaymentSourceAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'source_type', 'is_active', 'auto_sync', 
        'sync_frequency', 'last_sync', 'created_at'
    ]
    list_filter = ['source_type', 'is_active', 'auto_sync', 'sync_frequency']
    search_fields = ['name', 'description']
    ordering = ['name']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'source_type', 'description', 'is_active')
        }),
        ('API Configuration', {
            'fields': ('api_endpoint', 'api_credentials', 'api_headers', 'api_mapping'),
            'classes': ('collapse',),
            'description': 'Configure API connection details. Credentials are encrypted for security.'
        }),
        ('Sync Settings', {
            'fields': ('auto_sync', 'sync_frequency', 'last_sync'),
            'classes': ('collapse',)
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        if obj and obj.pk:
            return ['source_type']
        return []
    
    def formfield_for_dbfield(self, db_field, **kwargs):
        formfield = super().formfield_for_dbfield(db_field, **kwargs)
        
        if db_field.name == 'api_credentials':
            formfield.widget.attrs['placeholder'] = (
                '{"api_key": "your_key", "secret": "your_secret"}'
            )
            formfield.help_text = (
                'Enter API credentials in JSON format. '
                'Sensitive data will be encrypted for security.'
            )
        
        return formfield


@admin.register(RepaymentBatch)
class RepaymentBatchAdmin(admin.ModelAdmin):
    list_display = [
        'batch_reference', 'source', 'status', 'total_records',
        'processed_records', 'failed_records', 'success_rate', 'processed_by',
        'created_at', 'completed_at'
    ]
    list_filter = ['status', 'source', 'created_at']
    search_fields = ['batch_reference', 'source__name']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Batch Information', {
            'fields': ('source', 'status', 'processed_by')
        }),
        ('Processing Results', {
            'fields': (
                'total_records', 'processed_records', 'failed_records',
                'success_details', 'error_details'
            ),
            'classes': ('collapse',)
        }),
        ('File Upload', {
            'fields': ('csv_file',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'started_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['total_records', 'processed_records', 'failed_records']
    
    def success_rate(self, obj):
        if obj.total_records > 0:
            rate = (obj.processed_records / obj.total_records) * 100
            if rate >= 90:
                color = 'green'
            elif rate >= 70:
                color = 'orange'
            else:
                color = 'red'
            return format_html(
                '<span style="color: {}; font-weight: bold;">{:.1f}%</span>',
                color, rate
            )
        return '-'
    success_rate.short_description = 'Success rate of batch processing'


@admin.register(RepaymentImport)
class RepaymentImportAdmin(admin.ModelAdmin):
    list_display = [
        'batch', 'loan', 'reference_number', 'amount', 'status',
        'error_message', 'row_number', 'processed_at'
    ]
    list_filter = ['status', 'batch', 'payment_date']
    search_fields = [
        'reference_number', 'loan__customer__full_name', 
        'loan__id', 'payer_name'
    ]
    ordering = ['batch', 'row_number']
    raw_id_fields = ['loan', 'batch']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(batch__source__in=request.user.managed_sources.all() if hasattr(request.user, 'managed_sources') else RepaymentSource.objects.none())


@admin.register(APIConnectorLog)
class APIConnectorLogAdmin(admin.ModelAdmin):
    list_display = [
        'source', 'action_type', 'success', 'status_code',
        'repayments_found', 'repayments_processed', 'created_at'
    ]
    list_filter = ['action_type', 'success', 'source', 'created_at']
    search_fields = ['source__name', 'error_message']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Log Information', {
            'fields': ('source', 'action_type', 'success', 'status_code')
        }),
        ('Results', {
            'fields': (
                'repayments_found', 'repayments_processed',
                'request_data', 'response_data'
            ),
            'classes': ('collapse',)
        }),
        ('Error Details', {
            'fields': ('error_message', 'error_details'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = [
        'source', 'action_type', 'success', 'status_code',
        'repayments_found', 'repayments_processed',
        'request_data', 'response_data', 'error_message', 'error_details'
    ]
    
    def has_add_permission(self, request):
        return False  # Logs are read-only
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
