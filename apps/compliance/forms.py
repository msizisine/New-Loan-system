from django import forms
from .models import ComplianceReport, NCRRegistration


class ComplianceReportForm(forms.ModelForm):
    """Form for editing NCR compliance reports"""

    class Meta:
        model = ComplianceReport
        fields = [
            'report_type', 'period_start', 'period_end',
            'ncr_registration',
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
            # Report files
            'report_file', 'supporting_documents',
            'status',
        ]
        widgets = {
            'period_start': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'period_end': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'ncr_registration': forms.Select(attrs={'class': 'form-control'}),
            'report_type': forms.Select(attrs={'class': 'form-control'}),
            'auditor_report_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'auditor_assurance_type': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'risk_assessment_conducted': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'risk_mitigation_strategies': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'auditor_findings': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add form-control class to all text inputs
        for field_name, field in self.fields.items():
            if field.widget.__class__.__name__ in ['TextInput', 'NumberInput']:
                field.widget.attrs.update({'class': 'form-control'})
