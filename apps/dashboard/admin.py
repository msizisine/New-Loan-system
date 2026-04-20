from django.contrib import admin
from django.utils.html import format_html
from .models import (
    DashboardMetric, PortfolioSummary, RiskReport, 
    PerformanceReport, UserActivity, SystemAlert
)


@admin.register(DashboardMetric)
class DashboardMetricAdmin(admin.ModelAdmin):
    list_display = [
        'metric_type', 'value', 'date', 'change_percentage',
        'comparison_period'
    ]
    list_filter = [
        'metric_type', 'date'
    ]
    search_fields = ['metric_type']
    readonly_fields = ['created_at']


@admin.register(PortfolioSummary)
class PortfolioSummaryAdmin(admin.ModelAdmin):
    list_display = [
        'date', 'total_customers', 'active_loans', 'total_disbursed',
        'total_outstanding', 'arrears_percentage', 'approval_rate'
    ]
    list_filter = ['date']
    search_fields = ['date']
    readonly_fields = [
        'created_at', 'total_customers', 'new_customers', 'active_customers',
        'total_loans', 'active_loans', 'new_loans', 'completed_loans',
        'total_disbursed', 'total_outstanding', 'total_repaid',
        'loans_in_arrears', 'arrears_amount', 'arrears_percentage',
        'applications_received', 'applications_approved', 'applications_rejected',
        'approval_rate'
    ]
    
    actions = ['calculate_daily_metrics']
    
    def calculate_daily_metrics(self, request, queryset):
        for summary in queryset:
            summary.calculate_metrics()
        self.message_user(request, f'Metrics calculated for {queryset.count()} summaries.')
    calculate_daily_metrics.short_description = 'Calculate daily metrics'


@admin.register(RiskReport)
class RiskReportAdmin(admin.ModelAdmin):
    list_display = [
        'report_date', 'overall_risk_level', 'credit_risk_score',
        'liquidity_risk_score', 'high_risk_loans', 'default_rate'
    ]
    list_filter = [
        'overall_risk_level', 'report_date'
    ]
    search_fields = ['risk_summary', 'recommendations']
    readonly_fields = ['created_at']
    
    actions = ['calculate_risk_scores']
    
    def calculate_risk_scores(self, request, queryset):
        for report in queryset:
            report.calculate_risk_scores()
        self.message_user(request, f'Risk scores calculated for {queryset.count()} reports.')
    calculate_risk_scores.short_description = 'Calculate risk scores'


@admin.register(PerformanceReport)
class PerformanceReportAdmin(admin.ModelAdmin):
    list_display = [
        'report_date', 'period_type', 'loan_growth_rate',
        'customer_growth_rate', 'profitability_margin', 'net_profit'
    ]
    list_filter = [
        'period_type', 'report_date'
    ]
    search_fields = ['performance_summary', 'key_insights']
    readonly_fields = ['created_at']


@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'action', 'module', 'response_time',
        'ip_address', 'timestamp'
    ]
    list_filter = [
        'module', 'action', 'timestamp'
    ]
    search_fields = [
        'user__username', 'action', 'module'
    ]
    readonly_fields = [
        'user', 'action', 'module', 'response_time',
        'ip_address', 'user_agent', 'timestamp'
    ]
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(SystemAlert)
class SystemAlertAdmin(admin.ModelAdmin):
    list_display = [
        'severity', 'alert_type', 'title', 'is_active',
        'acknowledged', 'created_at'
    ]
    list_filter = [
        'severity', 'alert_type', 'is_active', 'acknowledged'
    ]
    search_fields = ['title', 'message']
    readonly_fields = ['created_at', 'resolved_at']
    
    actions = ['acknowledge_alerts', 'resolve_alerts']
    
    def acknowledge_alerts(self, request, queryset):
        count = queryset.filter(acknowledged=False).update(
            acknowledged=True,
            acknowledged_by=request.user,
            acknowledged_at=timezone.now()
        )
        self.message_user(request, f'{count} alerts acknowledged.')
    acknowledge_alerts.short_description = 'Acknowledge alerts'
    
    def resolve_alerts(self, request, queryset):
        count = queryset.filter(is_active=True).update(
            is_active=False,
            resolved_at=timezone.now()
        )
        self.message_user(request, f'{count} alerts resolved.')
    resolve_alerts.short_description = 'Resolve alerts'
