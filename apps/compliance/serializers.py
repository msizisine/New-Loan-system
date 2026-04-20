from rest_framework import serializers
from .models import (
    NCRRegistration, ComplianceReport, AuditLog, RegulatoryAlert,
    DocumentRetention, ComplianceCheck, FICReport
)


class NCRRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = NCRRegistration
        fields = [
            'id', 'registration_number', 'company_name', 'trading_name',
            'registration_date', 'expiry_date', 'physical_address',
            'postal_address', 'contact_number', 'email_address',
            'compliance_officer_name', 'compliance_officer_email',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class ComplianceReportSerializer(serializers.ModelSerializer):
    submitted_by_name = serializers.CharField(source='submitted_by.get_full_name', read_only=True)
    ncr_registration_number = serializers.CharField(source='ncr_registration.registration_number', read_only=True)
    ncr_company_name = serializers.CharField(source='ncr_registration.company_name', read_only=True)

    class Meta:
        model = ComplianceReport
        fields = [
            'id', 'report_type', 'period_start', 'period_end',
            # Registration Information
            'ncr_registration', 'ncr_registration_number', 'ncr_company_name',
            # Credit Agreement Statistics
            'total_applications', 'approved_loans', 'rejected_loans',
            'total_disbursed', 'total_repayments', 'terminated_agreements',
            'new_agreements_period',
            # Portfolio Statistics
            'active_loans', 'loans_in_arrears', 'written_off_loans',
            'arrears_percentage', 'total_portfolio_value',
            # Arrears by Aging Buckets
            'arrears_0_30_days', 'arrears_31_60_days',
            'arrears_61_90_days', 'arrears_over_90_days',
            # Interest Rate Compliance
            'average_interest_rate', 'maximum_interest_rate',
            'interest_rate_violations', 'interest_violations_amount',
            # FICA Compliance
            'fica_compliance_rate', 'fica_verified_customers',
            'fica_pending_customers',
            # Complaints Handling
            'total_complaints', 'complaints_resolved',
            'complaints_outstanding', 'complaints_within_timeline',
            # Staff Training
            'staff_trained_count', 'total_staff_count',
            'training_hours_completed',
            # Risk Management
            'risk_assessment_conducted', 'risk_mitigation_strategies',
            # Auditor Assurance
            'auditor_name', 'auditor_firm', 'auditor_report_date',
            'auditor_assurance_type', 'auditor_findings',
            # Report files and status
            'report_file', 'supporting_documents',
            'status', 'generated_date', 'submitted_date', 'submitted_by',
            'submitted_by_name'
        ]
        read_only_fields = [
            'generated_date', 'submitted_date', 'submitted_by',
            'ncr_registration_number', 'ncr_company_name'
        ]


class AuditLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = AuditLog
        fields = [
            'id', 'user', 'user_name', 'action_type', 'model_name',
            'object_id', 'object_repr', 'old_values', 'new_values',
            'ip_address', 'user_agent', 'timestamp'
        ]


class RegulatoryAlertSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    loan_id = serializers.CharField(source='loan.id', read_only=True)
    resolved_by_name = serializers.CharField(source='resolved_by.get_full_name', read_only=True)
    
    class Meta:
        model = RegulatoryAlert
        fields = [
            'id', 'alert_type', 'severity', 'title', 'description',
            'customer', 'customer_name', 'loan', 'loan_id', 'status',
            'resolution_notes', 'resolved_by', 'resolved_by_name',
            'resolved_date', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class DocumentRetentionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRetention
        fields = [
            'id', 'document_type', 'retention_period_years', 'legal_basis',
            'auto_delete', 'deletion_warning_days', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class ComplianceCheckSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComplianceCheck
        fields = [
            'id', 'check_type', 'name', 'description', 'is_active',
            'frequency', 'warning_threshold', 'critical_threshold',
            'last_run_date', 'last_run_result', 'created_at', 'updated_at'
        ]
        read_only_fields = ['last_run_date', 'last_run_result', 'created_at', 'updated_at']


class FICReportSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    reported_by_name = serializers.CharField(source='reported_by.get_full_name', read_only=True)
    
    class Meta:
        model = FICReport
        fields = [
            'id', 'report_type', 'transaction_date', 'transaction_amount',
            'currency', 'customer', 'customer_name', 'account_number',
            'account_holder_name', 'transaction_type', 'reporting_date',
            'reported_by', 'reported_by_name', 'suspicious_activity_description',
            'reason_for_suspicion', 'status', 'fic_reference_number',
            'supporting_documents', 'created_at', 'updated_at'
        ]
        read_only_fields = ['reporting_date', 'created_at', 'updated_at']
