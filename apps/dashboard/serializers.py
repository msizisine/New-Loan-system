from rest_framework import serializers
from .models import (
    DashboardMetric, PortfolioSummary, RiskReport, PerformanceReport,
    UserActivity, SystemAlert
)


class DashboardMetricSerializer(serializers.ModelSerializer):
    metric_display = serializers.CharField(source='get_metric_type_display', read_only=True)
    
    class Meta:
        model = DashboardMetric
        fields = [
            'id', 'metric_type', 'metric_display', 'value', 'date',
            'change_percentage', 'comparison_period', 'created_at'
        ]


class PortfolioSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioSummary
        fields = [
            'id', 'date', 'total_customers', 'new_customers', 'active_customers',
            'total_loans', 'active_loans', 'new_loans', 'completed_loans',
            'total_disbursed', 'total_outstanding', 'total_repaid',
            'loans_in_arrears', 'arrears_amount', 'arrears_percentage',
            'applications_received', 'applications_approved', 'applications_rejected',
            'approval_rate', 'created_at'
        ]


class RiskReportSerializer(serializers.ModelSerializer):
    risk_level_display = serializers.CharField(source='get_overall_risk_level_display', read_only=True)
    
    class Meta:
        model = RiskReport
        fields = [
            'id', 'report_date', 'overall_risk_level', 'risk_level_display',
            'portfolio_concentration', 'credit_risk_score', 'liquidity_risk_score',
            'operational_risk_score', 'high_risk_loans', 'overdue_loans',
            'default_rate', 'risk_summary', 'recommendations', 'created_at'
        ]


class PerformanceReportSerializer(serializers.ModelSerializer):
    period_display = serializers.CharField(source='get_period_type_display', read_only=True)
    
    class Meta:
        model = PerformanceReport
        fields = [
            'id', 'report_date', 'period_type', 'period_display',
            'loan_growth_rate', 'customer_growth_rate', 'profitability_margin',
            'collection_efficiency', 'average_processing_time',
            'customer_satisfaction_score', 'interest_income', 'fee_income',
            'operating_costs', 'net_profit', 'performance_summary',
            'key_insights', 'created_at'
        ]


class UserActivitySerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = UserActivity
        fields = [
            'id', 'user', 'user_name', 'action', 'module',
            'response_time', 'ip_address', 'user_agent', 'timestamp'
        ]


class SystemAlertSerializer(serializers.ModelSerializer):
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    alert_type_display = serializers.CharField(source='get_alert_type_display', read_only=True)
    acknowledged_by_name = serializers.CharField(source='acknowledged_by.get_full_name', read_only=True)
    
    class Meta:
        model = SystemAlert
        fields = [
            'id', 'alert_type', 'alert_type_display', 'severity', 'severity_display',
            'title', 'message', 'is_active', 'acknowledged', 'acknowledged_by',
            'acknowledged_by_name', 'acknowledged_at', 'source', 'reference_id',
            'created_at', 'resolved_at'
        ]
