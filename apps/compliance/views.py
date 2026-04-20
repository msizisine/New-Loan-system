from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.http import HttpResponse
from django.template.loader import render_to_string
import csv
import io
from .models import (
    NCRRegistration, ComplianceReport, AuditLog, RegulatoryAlert,
    DocumentRetention, ComplianceCheck, FICReport
)
from .serializers import (
    NCRRegistrationSerializer, ComplianceReportSerializer, AuditLogSerializer,
    RegulatoryAlertSerializer, DocumentRetentionSerializer, ComplianceCheckSerializer,
    FICReportSerializer
)


class NCRRegistrationViewSet(viewsets.ModelViewSet):
    queryset = NCRRegistration.objects.all()
    serializer_class = NCRRegistrationSerializer
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ['company_name', 'trading_name', 'registration_number']
    ordering = ['-registration_date']


class ComplianceReportViewSet(viewsets.ModelViewSet):
    queryset = ComplianceReport.objects.all()
    serializer_class = ComplianceReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['report_type', 'status']
    search_fields = ['report_type']
    ordering = ['-generated_date']
    
    @action(detail=True, methods=['post'])
    def generate_data(self, request, pk=None):
        report = self.get_object()
        report.generate_report_data()
        
        return Response({
            'status': 'Report data generated',
            'total_applications': report.total_applications,
            'approved_loans': report.approved_loans,
            'total_disbursed': report.total_disbursed
        })
    
    @action(detail=True, methods=['post'])
    def submit_report(self, request, pk=None):
        report = self.get_object()
        report.status = 'SUBMITTED'
        report.submitted_by = request.user
        report.submitted_date = timezone.now()
        report.save()
        
        return Response({
            'status': 'Report submitted',
            'submitted_date': report.submitted_date,
            'submitted_by': request.user.get_full_name()
        })
    
    @action(detail=True, methods=['get'])
    def view(self, request, pk=None):
        """View the report as HTML"""
        report = self.get_object()
        html_content = render_to_string('compliance/report_view.html', {'report': report})
        return HttpResponse(html_content)
    
    @action(detail=True, methods=['get'])
    def download_pdf(self, request, pk=None):
        """Download the report as PDF (returns HTML for browser print to PDF)"""
        report = self.get_object()
        html_content = render_to_string('compliance/report_pdf.html', {'report': report})
        
        response = HttpResponse(html_content, content_type='text/html')
        response['Content-Disposition'] = f'inline; filename="{report.get_report_type_display()}_{report.period_start}.html"'
        response['X-PDF-Download-Hint'] = 'Use browser print to save as PDF'
        return response
    
    @action(detail=True, methods=['get'])
    def download_csv(self, request, pk=None):
        """Download the report as CSV"""
        report = self.get_object()
        
        # Create CSV content
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['Field', 'Value'])
        
        # Write report data
        writer.writerow(['Report Type', report.get_report_type_display()])
        writer.writerow(['Period Start', report.period_start])
        writer.writerow(['Period End', report.period_end])
        writer.writerow(['Generated Date', report.generated_date])
        writer.writerow(['Status', report.get_status_display()])
        writer.writerow([])
        
        # Credit Agreement Statistics
        writer.writerow(['Credit Agreement Statistics'])
        writer.writerow(['Total Applications', report.total_applications])
        writer.writerow(['Approved Loans', report.approved_loans])
        writer.writerow(['Rejected Loans', report.rejected_loans])
        writer.writerow(['Total Disbursed', report.total_disbursed])
        writer.writerow(['Total Repayments', report.total_repayments])
        writer.writerow(['Terminated Agreements', report.terminated_agreements])
        writer.writerow(['New Agreements Period', report.new_agreements_period])
        writer.writerow([])
        
        # Portfolio Statistics
        writer.writerow(['Portfolio Statistics'])
        writer.writerow(['Active Loans', report.active_loans])
        writer.writerow(['Loans in Arrears', report.loans_in_arrears])
        writer.writerow(['Written Off Loans', report.written_off_loans])
        writer.writerow(['Arrears Percentage', report.arrears_percentage])
        writer.writerow(['Total Portfolio Value', report.total_portfolio_value])
        writer.writerow([])
        
        # Arrears by Aging Buckets
        writer.writerow(['Arrears by Aging Buckets'])
        writer.writerow(['0-30 Days', report.arrears_0_30_days])
        writer.writerow(['31-60 Days', report.arrears_31_60_days])
        writer.writerow(['61-90 Days', report.arrears_61_90_days])
        writer.writerow(['Over 90 Days', report.arrears_over_90_days])
        writer.writerow([])
        
        # Interest Rate Compliance
        writer.writerow(['Interest Rate Compliance'])
        writer.writerow(['Average Interest Rate', report.average_interest_rate])
        writer.writerow(['Maximum Interest Rate', report.maximum_interest_rate])
        writer.writerow(['Interest Rate Violations', report.interest_rate_violations])
        writer.writerow(['Interest Violations Amount', report.interest_violations_amount])
        writer.writerow([])
        
        # FICA Compliance
        writer.writerow(['FICA Compliance'])
        writer.writerow(['FICA Compliance Rate', report.fica_compliance_rate])
        writer.writerow(['FICA Verified Customers', report.fica_verified_customers])
        writer.writerow(['FICA Pending Customers', report.fica_pending_customers])
        writer.writerow([])
        
        # Complaints Handling
        writer.writerow(['Complaints Handling'])
        writer.writerow(['Total Complaints', report.total_complaints])
        writer.writerow(['Complaints Resolved', report.complaints_resolved])
        writer.writerow(['Complaints Outstanding', report.complaints_outstanding])
        writer.writerow(['Complaints Within Timeline', report.complaints_within_timeline])
        writer.writerow([])
        
        # Staff Training
        writer.writerow(['Staff Training'])
        writer.writerow(['Staff Trained Count', report.staff_trained_count])
        writer.writerow(['Total Staff Count', report.total_staff_count])
        writer.writerow(['Training Hours Completed', report.training_hours_completed])
        writer.writerow([])
        
        # Risk Management
        writer.writerow(['Risk Management'])
        writer.writerow(['Risk Assessment Conducted', report.risk_assessment_conducted])
        writer.writerow(['Risk Mitigation Strategies', report.risk_mitigation_strategies])
        writer.writerow([])
        
        # Auditor Assurance
        writer.writerow(['Auditor Assurance'])
        writer.writerow(['Auditor Name', report.auditor_name])
        writer.writerow(['Auditor Firm', report.auditor_firm])
        writer.writerow(['Auditor Report Date', report.auditor_report_date])
        writer.writerow(['Auditor Assurance Type', report.get_auditor_assurance_type_display()])
        writer.writerow(['Auditor Findings', report.auditor_findings])
        
        # Create response
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{report.get_report_type_display()}_{report.period_start}.csv"'
        return response


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['user', 'action_type', 'model_name']
    search_fields = ['user__username', 'model_name', 'object_repr']
    ordering = ['-timestamp']


class RegulatoryAlertViewSet(viewsets.ModelViewSet):
    queryset = RegulatoryAlert.objects.all()
    serializer_class = RegulatoryAlertSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['alert_type', 'severity', 'status']
    search_fields = ['title', 'description']
    ordering = ['-created_at']
    
    @action(detail=True, methods=['post'])
    def investigate(self, request, pk=None):
        alert = self.get_object()
        alert.status = 'INVESTIGATING'
        alert.save()
        
        return Response({
            'status': 'Alert marked as investigating'
        })
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        alert = self.get_object()
        resolution_notes = request.data.get('resolution_notes', '')
        alert.status = 'RESOLVED'
        alert.resolution_notes = resolution_notes
        alert.resolved_by = request.user
        alert.resolved_date = timezone.now()
        alert.save()
        
        return Response({
            'status': 'Alert resolved',
            'resolved_date': alert.resolved_date,
            'resolved_by': request.user.get_full_name()
        })


class DocumentRetentionViewSet(viewsets.ModelViewSet):
    queryset = DocumentRetention.objects.all()
    serializer_class = DocumentRetentionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['document_type', 'auto_delete', 'is_active']
    search_fields = ['document_type', 'legal_basis']
    ordering = ['document_type']


class ComplianceCheckViewSet(viewsets.ModelViewSet):
    queryset = ComplianceCheck.objects.all()
    serializer_class = ComplianceCheckSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['check_type', 'frequency', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['name']
    
    @action(detail=True, methods=['post'])
    def run_check(self, request, pk=None):
        check = self.get_object()
        results = check.run_check()
        
        return Response({
            'check_name': check.name,
            'results': results,
            'last_run_date': check.last_run_date
        })
    
    @action(detail=False, methods=['post'])
    def run_all_checks(self, request):
        """Run all active compliance checks"""
        results = []
        active_checks = ComplianceCheck.objects.filter(is_active=True)
        
        for check in active_checks:
            result = check.run_check()
            results.append({
                'check_name': check.name,
                'check_type': check.check_type,
                'passed': result['passed'],
                'warnings': result.get('warnings', []),
                'errors': result.get('errors', [])
            })
        
        return Response({
            'status': 'All compliance checks completed',
            'results': results,
            'total_checks': len(results)
        })


class FICReportViewSet(viewsets.ModelViewSet):
    queryset = FICReport.objects.all()
    serializer_class = FICReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['report_type', 'status', 'transaction_date']
    search_fields = ['account_number', 'account_holder_name', 'fic_reference_number']
    ordering = ['-transaction_date']
    
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """Submit FIC report to FIC"""
        report = self.get_object()
        report.status = 'SUBMITTED'
        report.save()
        
        return Response({
            'status': 'FIC report submitted',
            'fic_reference_number': report.fic_reference_number
        })
    
    @action(detail=True, methods=['get'])
    def view(self, request, pk=None):
        """View the FIC report as HTML"""
        report = self.get_object()
        html_content = render_to_string('compliance/fic_report_view.html', {'report': report})
        return HttpResponse(html_content)
    
    @action(detail=True, methods=['get'])
    def download_pdf(self, request, pk=None):
        """Download the FIC report as PDF (returns HTML for browser print to PDF)"""
        report = self.get_object()
        html_content = render_to_string('compliance/fic_report_pdf.html', {'report': report})
        
        response = HttpResponse(html_content, content_type='text/html')
        response['Content-Disposition'] = f'inline; filename="FIC_{report.get_report_type_display()}_{report.transaction_date}.html"'
        response['X-PDF-Download-Hint'] = 'Use browser print to save as PDF'
        return response
