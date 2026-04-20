"""
Normal views for compliance management (non-admin interface)
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count, Avg, Max
from django.template.loader import render_to_string
from datetime import date, timedelta
from decimal import Decimal
import json
import csv
import io

from .models import (
    NCRRegistration, ComplianceReport, AuditLog, RegulatoryAlert,
    DocumentRetention, ComplianceCheck, FICReport
)
from apps.loans.models import Loan, LoanApplication
from apps.customers.models import Customer
from .forms import ComplianceReportForm


def is_staff_user(user):
    """Check if user is staff"""
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_staff_user)
def compliance_dashboard(request):
    """Main compliance dashboard"""
    # Get compliance statistics
    today = timezone.now().date()
    month_start = today.replace(day=1)
    
    stats = {
        'reports': {
            'total': ComplianceReport.objects.count(),
            'this_month': ComplianceReport.objects.filter(
                generated_date__gte=month_start
            ).count(),
            'submitted': ComplianceReport.objects.filter(status='SUBMITTED').count(),
            'approved': ComplianceReport.objects.filter(status='APPROVED').count(),
        },
        'fic_reports': {
            'total': FICReport.objects.count(),
            'this_month': FICReport.objects.filter(
                created_at__gte=month_start
            ).count(),
            'pending': FICReport.objects.filter(status='PENDING').count(),
            'submitted': FICReport.objects.filter(status='SUBMITTED').count(),
        },
        'alerts': {
            'total': RegulatoryAlert.objects.count(),
            'open': RegulatoryAlert.objects.filter(status='OPEN').count(),
            'high_priority': RegulatoryAlert.objects.filter(
                severity__in=['HIGH', 'CRITICAL']
            ).count(),
            'resolved_this_month': RegulatoryAlert.objects.filter(
                resolved_date__gte=month_start
            ).count(),
        },
        'checks': {
            'total': ComplianceCheck.objects.count(),
            'active': ComplianceCheck.objects.filter(is_active=True).count(),
            'last_run': ComplianceCheck.objects.aggregate(
                latest=Max('last_run_date')
            )['latest'],
        },
        'audits': {
            'total': AuditLog.objects.count(),
            'today': AuditLog.objects.filter(
                timestamp__date=today
            ).count(),
            'this_month': AuditLog.objects.filter(
                timestamp__gte=month_start
            ).count(),
        },
    }
    
    # Get recent activity
    recent_reports = ComplianceReport.objects.order_by('-generated_date')[:5]
    recent_alerts = RegulatoryAlert.objects.order_by('-created_at')[:5]
    recent_audits = AuditLog.objects.order_by('-timestamp')[:5]
    
    # Combine recent activity
    recent_activity = []
    
    for report in recent_reports:
        recent_activity.append({
            'type': 'report',
            'description': f'{report.get_report_type_display()} generated',
            'date': report.generated_date,
            'status': report.get_status_display(),
            'reference': report.id,
        })
    
    for alert in recent_alerts:
        recent_activity.append({
            'type': 'alert',
            'description': f'{alert.get_alert_type_display()} - {alert.title}',
            'date': alert.created_at,
            'status': alert.get_status_display(),
            'severity': alert.get_severity_display(),
            'reference': alert.id,
        })
    
    for audit in recent_audits:
        recent_activity.append({
            'type': 'audit',
            'description': f'{audit.get_action_type_display()} - {audit.model_name}',
            'date': audit.timestamp,
            'status': audit.action_type,
            'user': audit.user.username,
            'reference': audit.id,
        })
    
    # Sort by date
    recent_activity.sort(key=lambda x: x['date'], reverse=True)
    recent_activity = recent_activity[:10]  # Show top 10
    
    context = {
        'stats': stats,
        'recent_activity': recent_activity,
    }
    
    return render(request, 'compliance/normal/dashboard.html', context)


@login_required
@user_passes_test(is_staff_user)
def compliance_reports_list(request):
    """List compliance reports"""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    report_type = request.GET.get('report_type', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Base queryset
    reports = ComplianceReport.objects.select_related(
        'submitted_by'
    ).order_by('-generated_date')
    
    # Apply filters
    if status_filter:
        reports = reports.filter(status=status_filter)
    
    if report_type:
        reports = reports.filter(report_type=report_type)
    
    if date_from:
        try:
            date_from = date.fromisoformat(date_from)
            reports = reports.filter(generated_date__date__gte=date_from)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to = date.fromisoformat(date_to)
            reports = reports.filter(generated_date__date__lte=date_to)
        except ValueError:
            pass
    
    # Pagination
    paginator = Paginator(reports, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'reports': page_obj,
        'total_reports': paginator.count,
        'filters': {
            'status': status_filter,
            'report_type': report_type,
            'date_from': date_from,
            'date_to': date_to,
        },
        'title': 'Compliance Reports'
    }
    
    return render(request, 'compliance/normal/reports_list.html', context)


@login_required
@user_passes_test(is_staff_user)
def compliance_report_create(request):
    """Create new compliance report"""
    from django import forms as django_forms
    from django.utils import timezone
    
    class SimpleComplianceReportForm(django_forms.Form):
        """Simple form for creating compliance reports"""
        report_type = django_forms.ChoiceField(
            choices=[
                ('FORM_39', 'NCR Form 39 - Statistical Returns'),
                ('QUARTERLY', 'Quarterly Report'),
                ('ANNUAL', 'Annual Report'),
                ('ANNUAL_COMPLIANCE', 'Annual Compliance Report'),
                ('FINANCIAL_OPERATIONAL', 'Financial and Operational Return'),
                ('CREDIT_BUREAU', 'Credit Bureau Report'),
                ('ADHOC', 'Ad-hoc Report'),
            ],
            widget=django_forms.Select(attrs={'class': 'form-control'})
        )
        ncr_registration = django_forms.ModelChoiceField(
            queryset=NCRRegistration.objects.all(),
            empty_label="Select NCR Registration",
            required=False,
            widget=django_forms.Select(attrs={'class': 'form-control'})
        )
        period_start = django_forms.DateField(
            widget=django_forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            required=False,
            help_text="Leave blank to include all data"
        )
        period_end = django_forms.DateField(
            widget=django_forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            required=False,
            help_text="Leave blank to include all data"
        )
        status = django_forms.ChoiceField(
            choices=[
                ('DRAFT', 'Draft'),
                ('SUBMITTED', 'Submitted'),
            ],
            initial='DRAFT',
            widget=django_forms.Select(attrs={'class': 'form-control'})
        )
    
    if request.method == 'POST':
        form = SimpleComplianceReportForm(request.POST)
        if form.is_valid():
            # Create report with auto-generated data
            report = ComplianceReport.objects.create(
                report_type=form.cleaned_data['report_type'],
                ncr_registration=form.cleaned_data.get('ncr_registration'),
                period_start=form.cleaned_data['period_start'],
                period_end=form.cleaned_data['period_end'],
                status=form.cleaned_data['status'],
                submitted_by=request.user,
                generated_date=timezone.now()
            )
            # Auto-generate report data based on period
            report.generate_report_data()
            messages.success(request, 'Compliance report created and data generated successfully')
            return redirect('compliance_normal:report_detail', report_id=report.id)
        else:
            messages.error(request, 'Please correct the errors below')
    else:
        # Don't set default period - let user choose or leave blank for all data
        form = SimpleComplianceReportForm(initial={
            'report_type': 'FORM_39',
        })

    context = {
        'form': form,
        'title': 'Create New Compliance Report',
        'simple_form': True  # Flag to indicate this is the simple create form
    }

    return render(request, 'compliance/normal/report_create.html', context)


@login_required
@user_passes_test(is_staff_user)
def compliance_report_detail(request, report_id):
    """View compliance report details"""
    report = get_object_or_404(
        ComplianceReport.objects.select_related('submitted_by'),
        id=report_id
    )

    context = {
        'report': report,
        'title': f'Compliance Report - {report.get_report_type_display()}'
    }

    return render(request, 'compliance/normal/report_detail.html', context)


@login_required
@user_passes_test(is_staff_user)
def compliance_report_edit(request, report_id):
    """Edit compliance report"""
    report = get_object_or_404(ComplianceReport, id=report_id)

    if request.method == 'POST':
        form = ComplianceReportForm(request.POST, request.FILES, instance=report)
        if form.is_valid():
            form.save()
            messages.success(request, 'Compliance report updated successfully')
            return redirect('compliance_normal:report_detail', report_id=report.id)
        else:
            messages.error(request, 'Please correct the errors below')
    else:
        form = ComplianceReportForm(instance=report)

    context = {
        'form': form,
        'report': report,
        'title': f'Edit Compliance Report - {report.get_report_type_display()}'
    }

    return render(request, 'compliance/normal/report_edit.html', context)


@login_required
@user_passes_test(is_staff_user)
@require_POST
def generate_compliance_report_data(request, report_id):
    """Generate compliance report data via AJAX"""
    report = get_object_or_404(ComplianceReport, id=report_id)

    try:
        report.generate_report_data()
        return JsonResponse({
            'success': True,
            'message': 'Report data generated successfully'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error generating report data: {str(e)}'
        }, status=400)


@login_required
@user_passes_test(is_staff_user)
def regulatory_alerts_list(request):
    """List regulatory alerts"""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    severity_filter = request.GET.get('severity', '')
    alert_type = request.GET.get('alert_type', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Base queryset
    alerts = RegulatoryAlert.objects.select_related(
        'customer', 'loan', 'resolved_by'
    ).order_by('-created_at')
    
    # Apply filters
    if status_filter:
        alerts = alerts.filter(status=status_filter)
    
    if severity_filter:
        alerts = alerts.filter(severity=severity_filter)
    
    if alert_type:
        alerts = alerts.filter(alert_type=alert_type)
    
    if date_from:
        try:
            date_from = date.fromisoformat(date_from)
            alerts = alerts.filter(created_at__date__gte=date_from)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to = date.fromisoformat(date_to)
            alerts = alerts.filter(created_at__date__lte=date_to)
        except ValueError:
            pass
    
    # Pagination
    paginator = Paginator(alerts, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'alerts': page_obj,
        'total_alerts': paginator.count,
        'filters': {
            'status': status_filter,
            'severity': severity_filter,
            'alert_type': alert_type,
            'date_from': date_from,
            'date_to': date_to,
        },
        'title': 'Regulatory Alerts'
    }
    
    return render(request, 'compliance/normal/alerts_list.html', context)


@login_required
@user_passes_test(is_staff_user)
def audit_logs_list(request):
    """List audit logs"""
    # Get filter parameters
    action_filter = request.GET.get('action', '')
    user_filter = request.GET.get('user', '')
    model_filter = request.GET.get('model', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Base queryset
    logs = AuditLog.objects.select_related('user').order_by('-timestamp')
    
    # Apply filters
    if action_filter:
        logs = logs.filter(action_type=action_filter)
    
    if user_filter:
        logs = logs.filter(user__username__icontains=user_filter)
    
    if model_filter:
        logs = logs.filter(model_name__icontains=model_filter)
    
    if date_from:
        try:
            date_from = date.fromisoformat(date_from)
            logs = logs.filter(timestamp__date__gte=date_from)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to = date.fromisoformat(date_to)
            logs = logs.filter(timestamp__date__lte=date_to)
        except ValueError:
            pass
    
    # Pagination
    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'logs': page_obj,
        'total_logs': paginator.count,
        'filters': {
            'action': action_filter,
            'user': user_filter,
            'model': model_filter,
            'date_from': date_from,
            'date_to': date_to,
        },
        'title': 'Audit Logs'
    }
    
    return render(request, 'compliance/normal/audit_logs.html', context)


@login_required
@user_passes_test(is_staff_user)
def compliance_checks_list(request):
    """List compliance checks"""
    checks = ComplianceCheck.objects.all().order_by('name')
    
    context = {
        'checks': checks,
        'title': 'Compliance Checks'
    }
    
    return render(request, 'compliance/normal/checks_list.html', context)


@login_required
@user_passes_test(is_staff_user)
def document_retention_list(request):
    """List document retention policies"""
    retention_policies = DocumentRetention.objects.filter(
        is_active=True
    ).order_by('document_type')
    
    context = {
        'policies': retention_policies,
        'title': 'Document Retention'
    }
    
    return render(request, 'compliance/normal/retention_list.html', context)


@login_required
@user_passes_test(is_staff_user)
def ncr_registrations_list(request):
    """List NCR registrations"""
    registrations = NCRRegistration.objects.filter(
        is_active=True
    ).order_by('-registration_date')
    
    context = {
        'registrations': registrations,
        'title': 'NCR Registrations'
    }
    
    return render(request, 'compliance/normal/ncr_registrations.html', context)


@login_required
@user_passes_test(is_staff_user)
def fic_reports_list(request):
    """List FIC reports"""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    report_type = request.GET.get('report_type', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Base queryset
    fic_reports = FICReport.objects.select_related(
        'customer', 'reported_by'
    ).order_by('-transaction_date')
    
    # Apply filters
    if status_filter:
        fic_reports = fic_reports.filter(status=status_filter)
    
    if report_type:
        fic_reports = fic_reports.filter(report_type=report_type)
    
    if date_from:
        try:
            date_from = date.fromisoformat(date_from)
            fic_reports = fic_reports.filter(transaction_date__date__gte=date_from)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to = date.fromisoformat(date_to)
            fic_reports = fic_reports.filter(transaction_date__date__lte=date_to)
        except ValueError:
            pass
    
    # Pagination
    paginator = Paginator(fic_reports, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'reports': page_obj,
        'total_reports': paginator.count,
        'filters': {
            'status': status_filter,
            'report_type': report_type,
            'date_from': date_from,
            'date_to': date_to,
        },
        'title': 'FIC Reports'
    }
    
    return render(request, 'compliance/normal/fic_reports_list.html', context)


@login_required
@user_passes_test(is_staff_user)
def run_compliance_check(request, check_id):
    """Run a specific compliance check"""
    check = get_object_or_404(ComplianceCheck, id=check_id)
    
    if request.method == 'POST':
        try:
            results = check.run_check()
            
            if results['passed']:
                messages.success(request, f'Compliance check "{check.name}" completed successfully')
            else:
                messages.warning(request, f'Compliance check "{check.name}" completed with issues')
            
            return redirect('compliance_normal:checks_list')
            
        except Exception as e:
            messages.error(request, f'Error running compliance check: {str(e)}')
    
    context = {
        'check': check,
        'title': f'Run Compliance Check - {check.name}'
    }
    
    return render(request, 'compliance/normal/run_check.html', context)


@login_required
@user_passes_test(is_staff_user)
def resolve_alert(request, alert_id):
    """Resolve a regulatory alert"""
    alert = get_object_or_404(RegulatoryAlert, id=alert_id)
    
    if request.method == 'POST':
        resolution_notes = request.POST.get('resolution_notes', '')
        
        alert.status = 'RESOLVED'
        alert.resolution_notes = resolution_notes
        alert.resolved_by = request.user
        alert.resolved_date = timezone.now()
        alert.save()
        
        messages.success(request, f'Alert "{alert.title}" has been resolved')
        return redirect('compliance_normal:alerts_list')
    
    context = {
        'alert': alert,
        'title': f'Resolve Alert - {alert.title}'
    }
    
    return render(request, 'compliance/normal/resolve_alert.html', context)


# AJAX endpoints
@login_required
@user_passes_test(is_staff_user)
def ajax_compliance_stats(request):
    """AJAX endpoint for compliance statistics"""
    # Get date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if not date_from:
        date_from = (timezone.now() - timedelta(days=30)).date()
    else:
        date_from = date.fromisoformat(date_from)
    
    if not date_to:
        date_to = timezone.now().date()
    else:
        date_to = date.fromisoformat(date_to)
    
    # Get statistics
    stats = {
        'reports': {
            'total': ComplianceReport.objects.filter(
                generated_date__date__gte=date_from,
                generated_date__date__lte=date_to
            ).count(),
        },
        'alerts': {
            'total': RegulatoryAlert.objects.filter(
                created_at__date__gte=date_from,
                created_at__date__lte=date_to
            ).count(),
            'open': RegulatoryAlert.objects.filter(
                created_at__date__gte=date_from,
                created_at__date__lte=date_to,
                status='OPEN'
            ).count(),
        },
        'audits': {
            'total': AuditLog.objects.filter(
                timestamp__date__gte=date_from,
                timestamp__date__lte=date_to
            ).count(),
        },
    }
    
    return JsonResponse({
        'success': True,
        'data': stats
    })


@login_required
@user_passes_test(is_staff_user)
def compliance_report_view(request, report_id):
    """View compliance report as HTML"""
    report = get_object_or_404(ComplianceReport, id=report_id)
    return render(request, 'compliance/report_view.html', {'report': report})


@login_required
@user_passes_test(is_staff_user)
def compliance_report_download_pdf(request, report_id):
    """Download compliance report as PDF (HTML for browser print)"""
    report = get_object_or_404(ComplianceReport, id=report_id)
    html_content = render_to_string('compliance/report_pdf.html', {'report': report})
    
    response = HttpResponse(html_content, content_type='text/html')
    response['Content-Disposition'] = f'inline; filename="{report.get_report_type_display()}_{report.period_start}.html"'
    response['X-PDF-Download-Hint'] = 'Use browser print to save as PDF'
    return response


@login_required
@user_passes_test(is_staff_user)
def compliance_report_download_csv(request, report_id):
    """Download compliance report as CSV"""
    report = get_object_or_404(ComplianceReport, id=report_id)
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow(['Field', 'Value'])
    writer.writerow(['Report Type', report.get_report_type_display()])
    writer.writerow(['Period Start', report.period_start])
    writer.writerow(['Period End', report.period_end])
    writer.writerow(['Generated Date', report.generated_date])
    writer.writerow(['Status', report.get_status_display()])
    writer.writerow([])
    writer.writerow(['Credit Agreement Statistics'])
    writer.writerow(['Total Applications', report.total_applications])
    writer.writerow(['Approved Loans', report.approved_loans])
    writer.writerow(['Rejected Loans', report.rejected_loans])
    writer.writerow(['Total Disbursed', report.total_disbursed])
    writer.writerow(['Total Repayments', report.total_repayments])
    writer.writerow(['Terminated Agreements', report.terminated_agreements])
    writer.writerow([])
    writer.writerow(['Portfolio Statistics'])
    writer.writerow(['Active Loans', report.active_loans])
    writer.writerow(['Loans in Arrears', report.loans_in_arrears])
    writer.writerow(['Written Off Loans', report.written_off_loans])
    writer.writerow(['Arrears Percentage', report.arrears_percentage])
    writer.writerow(['Total Portfolio Value', report.total_portfolio_value])
    writer.writerow([])
    writer.writerow(['Arrears by Aging'])
    writer.writerow(['0-30 Days', report.arrears_0_30_days])
    writer.writerow(['31-60 Days', report.arrears_31_60_days])
    writer.writerow(['61-90 Days', report.arrears_61_90_days])
    writer.writerow(['Over 90 Days', report.arrears_over_90_days])
    
    response = HttpResponse(output.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{report.get_report_type_display()}_{report.period_start}.csv"'
    return response
