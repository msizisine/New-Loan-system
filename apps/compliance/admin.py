from django.contrib import admin
from django.utils.html import format_html
from .models import (
    NCRRegistration, ComplianceReport, AuditLog, RegulatoryAlert,
    DocumentRetention, ComplianceCheck
)


@admin.register(NCRRegistration)
class NCRRegistrationAdmin(admin.ModelAdmin):
    list_display = [
        'company_name', 'registration_number', 'trading_name',
        'registration_date', 'expiry_date', 'is_current', 'is_active'
    ]
    list_filter = ['registration_date', 'expiry_date', 'is_active']
    search_fields = [
        'company_name', 'trading_name', 'registration_number'
    ]
    readonly_fields = ['created_at', 'updated_at']
    
    def is_current(self, obj):
        if obj.is_current():
            return format_html('<span style="color: green;">✓ Current</span>')
        else:
            return format_html('<span style="color: red;">✗ Expired</span>')
    is_current.short_description = 'Registration Status'


@admin.register(ComplianceReport)
class ComplianceReportAdmin(admin.ModelAdmin):
    list_display = [
        'report_type', 'period_start', 'period_end', 'status',
        'total_applications', 'approved_loans', 'total_disbursed',
        'arrears_percentage', 'generated_date'
    ]
    list_filter = [
        'report_type', 'status', 'period_start', 'period_end'
    ]
    search_fields = ['report_type']
    readonly_fields = [
        'generated_date', 'total_applications', 'approved_loans',
        'rejected_loans', 'total_disbursed', 'active_loans',
        'loans_in_arrears', 'arrears_percentage'
    ]
    
    actions = ['generate_report_data', 'submit_reports']
    
    def generate_report_data(self, request, queryset):
        for report in queryset:
            report.generate_report_data()
        self.message_user(request, f'Report data generated for {queryset.count()} reports.')
    generate_report_data.short_description = 'Generate report data'
    
    def submit_reports(self, request, queryset):
        count = queryset.filter(status='DRAFT').update(
            status='SUBMITTED',
            submitted_by=request.user,
            submitted_date=timezone.now()
        )
        self.message_user(request, f'{count} reports submitted.')
    submit_reports.short_description = 'Submit reports'


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'action_type', 'model_name', 'object_repr',
        'timestamp', 'ip_address'
    ]
    list_filter = [
        'action_type', 'model_name', 'timestamp'
    ]
    search_fields = [
        'user__username', 'model_name', 'object_repr'
    ]
    readonly_fields = [
        'user', 'action_type', 'model_name', 'object_id',
        'object_repr', 'old_values', 'new_values',
        'ip_address', 'user_agent', 'timestamp'
    ]
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(RegulatoryAlert)
class RegulatoryAlertAdmin(admin.ModelAdmin):
    list_display = [
        'alert_type', 'severity', 'title', 'status',
        'customer', 'loan', 'created_at'
    ]
    list_filter = [
        'alert_type', 'severity', 'status', 'created_at'
    ]
    search_fields = [
        'title', 'description', 'customer__first_name',
        'customer__last_name', 'loan__id'
    ]
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['investigate_alerts', 'resolve_alerts']
    
    def investigate_alerts(self, request, queryset):
        count = queryset.filter(status='OPEN').update(status='INVESTIGATING')
        self.message_user(request, f'{count} alerts marked as investigating.')
    investigate_alerts.short_description = 'Mark as investigating'
    
    def resolve_alerts(self, request, queryset):
        count = queryset.filter(status__in=['OPEN', 'INVESTIGATING']).update(
            status='RESOLVED',
            resolved_by=request.user,
            resolved_date=timezone.now()
        )
        self.message_user(request, f'{count} alerts resolved.')
    resolve_alerts.short_description = 'Resolve alerts'


@admin.register(DocumentRetention)
class DocumentRetentionAdmin(admin.ModelAdmin):
    list_display = [
        'document_type', 'retention_period_years',
        'legal_basis', 'auto_delete', 'is_active'
    ]
    list_filter = [
        'document_type', 'auto_delete', 'is_active'
    ]
    search_fields = ['document_type', 'legal_basis']


@admin.register(ComplianceCheck)
class ComplianceCheckAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'check_type', 'frequency', 'is_active',
        'last_run_date', 'last_run_result'
    ]
    list_filter = [
        'check_type', 'frequency', 'is_active'
    ]
    search_fields = ['name', 'description']
    readonly_fields = [
        'last_run_date', 'last_run_result'
    ]
    
    actions = ['run_checks']
    
    def run_checks(self, request, queryset):
        results = []
        for check in queryset:
            result = check.run_check()
            results.append(f"{check.name}: {'PASSED' if result['passed'] else 'FAILED'}")
        
        self.message_user(request, f'Compliance checks completed:\n' + '\n'.join(results))
    run_checks.short_description = 'Run compliance checks'
