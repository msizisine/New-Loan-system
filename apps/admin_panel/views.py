"""
Superuser dashboard views for system management
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User, Group
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count, Avg
from datetime import date, timedelta
from decimal import Decimal
import json

from apps.loans.models import Loan, LoanProduct, LoanApplication
from apps.loans.models_charges import ChargeConfiguration, MonthlyCharge
from apps.customers.models import Customer
from apps.payments.models import Payment
from apps.compliance.models import ComplianceReport, ComplianceCheck
from .forms import (
    StaffUserForm, InterestRateForm, ChargeConfigForm, SystemSettingsForm,
    LoanProductForm, BulkActionForm, ComplianceReportForm, ComplianceSearchForm
)
from .services import DashboardService, UserManagementService, RateManagementService
from .services_compliance import ComplianceService


def is_superuser(user):
    """Check if user is superuser"""
    return user.is_superuser


@login_required
@user_passes_test(is_superuser)
def dashboard(request):
    """Main superuser dashboard"""
    dashboard_service = DashboardService()
    
    # Get system statistics
    stats = dashboard_service.get_system_statistics()
    
    # Get recent activity
    recent_activity = dashboard_service.get_recent_activity()
    
    # Get system health
    system_health = dashboard_service.get_system_health()
    
    # Get financial summary
    financial_summary = dashboard_service.get_financial_summary()
    
    context = {
        'stats': stats,
        'recent_activity': recent_activity,
        'system_health': system_health,
        'financial_summary': financial_summary,
    }
    
    return render(request, 'admin_panel/dashboard.html', context)


@login_required
@user_passes_test(is_superuser)
def staff_management(request):
    """Staff user management"""
    user_service = UserManagementService()
    
    if request.method == 'POST':
        form = StaffUserForm(request.POST)
        if form.is_valid():
            try:
                user_service.create_staff_user(
                    username=form.cleaned_data['username'],
                    email=form.cleaned_data['email'],
                    first_name=form.cleaned_data['first_name'],
                    last_name=form.cleaned_data['last_name'],
                    groups=form.cleaned_data['groups'],
                    permissions=form.cleaned_data['permissions']
                )
                messages.success(request, 'Staff user created successfully!')
                return redirect('admin_panel:staff_list')
            except Exception as e:
                messages.error(request, f'Error creating staff user: {str(e)}')
    else:
        form = StaffUserForm()
    
    # Get staff users list
    staff_users = user_service.get_staff_users()
    
    context = {
        'form': form,
        'staff_users': staff_users,
    }
    
    return render(request, 'admin_panel/staff_management.html', context)


@login_required
@user_passes_test(is_superuser)
def staff_list(request):
    """List all staff users"""
    user_service = UserManagementService()
    
    # Get search parameters
    search = request.GET.get('search', '')
    group_filter = request.GET.get('group', '')
    status_filter = request.GET.get('status', '')
    
    # Get filtered staff users
    staff_users = user_service.get_staff_users(
        search=search,
        group=group_filter,
        status=status_filter
    )
    
    # Pagination
    paginator = Paginator(staff_users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'staff_users': page_obj,
        'total_users': paginator.count,
        'filters': {
            'search': search,
            'group': group_filter,
            'status': status_filter,
        }
    }
    
    return render(request, 'admin_panel/staff_list.html', context)


@login_required
@user_passes_test(is_superuser)
def edit_staff_user(request, user_id):
    """Edit staff user"""
    user_service = UserManagementService()
    staff_user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = StaffUserForm(request.POST, instance=staff_user)
        if form.is_valid():
            try:
                user_service.update_staff_user(
                    user=staff_user,
                    groups=form.cleaned_data['groups'],
                    permissions=form.cleaned_data['permissions'],
                    is_active=form.cleaned_data.get('is_active', True)
                )
                messages.success(request, 'Staff user updated successfully!')
                return redirect('admin_panel:staff_list')
            except Exception as e:
                messages.error(request, f'Error updating staff user: {str(e)}')
    else:
        form = StaffUserForm(instance=staff_user)
    
    context = {
        'form': form,
        'staff_user': staff_user,
    }
    
    return render(request, 'admin_panel/edit_staff_user.html', context)


@login_required
@user_passes_test(is_superuser)
@require_POST
def toggle_staff_user(request, user_id):
    """Toggle staff user active status"""
    user_service = UserManagementService()
    staff_user = get_object_or_404(User, id=user_id)
    
    try:
        user_service.toggle_user_status(staff_user)
        status = 'activated' if staff_user.is_active else 'deactivated'
        messages.success(request, f'Staff user {status} successfully!')
    except Exception as e:
        messages.error(request, f'Error toggling user status: {str(e)}')
    
    return redirect('admin_panel:staff_list')


@login_required
@user_passes_test(is_superuser)
def rate_management(request):
    """Interest rate and charge management"""
    rate_service = RateManagementService()
    
    # Get current rates
    current_rates = rate_service.get_current_rates()
    
    # Get rate history
    rate_history = rate_service.get_rate_history()
    
    context = {
        'current_rates': current_rates,
        'rate_history': rate_history,
    }
    
    return render(request, 'admin_panel/rate_management.html', context)


@login_required
@user_passes_test(is_superuser)
def update_interest_rate(request):
    """Update interest rates"""
    rate_service = RateManagementService()
    
    if request.method == 'POST':
        form = InterestRateForm(request.POST)
        if form.is_valid():
            try:
                rate_service.update_interest_rate(
                    product_id=form.cleaned_data['loan_product'],
                    new_rate=form.cleaned_data['interest_rate'],
                    effective_date=form.cleaned_data['effective_date'],
                    reason=form.cleaned_data['reason'],
                    updated_by=request.user
                )
                messages.success(request, 'Interest rate updated successfully!')
                return redirect('admin_panel:rate_management')
            except Exception as e:
                messages.error(request, f'Error updating interest rate: {str(e)}')
    else:
        form = InterestRateForm()
    
    context = {
        'form': form,
    }
    
    return render(request, 'admin_panel/update_interest_rate.html', context)


@login_required
@user_passes_test(is_superuser)
def charge_management(request):
    """Charge management interface"""
    rate_service = RateManagementService()
    
    # Get current charge configurations
    charge_configs = rate_service.get_charge_configurations()
    
    context = {
        'charge_configs': charge_configs,
    }
    
    return render(request, 'admin_panel/charge_management.html', context)


@login_required
@user_passes_test(is_superuser)
def update_charge_config(request, config_id=None):
    """Update charge configuration"""
    rate_service = RateManagementService()
    
    if config_id:
        config = get_object_or_404(ChargeConfiguration, id=config_id)
        form = ChargeConfigForm(instance=config)
    else:
        config = None
        form = ChargeConfigForm()
    
    if request.method == 'POST':
        form = ChargeConfigForm(request.POST, instance=config)
        if form.is_valid():
            try:
                rate_service.update_charge_config(
                    config=form.save(commit=False),
                    updated_by=request.user
                )
                messages.success(request, 'Charge configuration updated successfully!')
                return redirect('admin_panel:charge_management')
            except Exception as e:
                messages.error(request, f'Error updating charge config: {str(e)}')
    
    context = {
        'form': form,
        'config': config,
    }
    
    return render(request, 'admin_panel/update_charge_config.html', context)


@login_required
@user_passes_test(is_superuser)
def loan_products(request):
    """Loan product management"""
    products = LoanProduct.objects.all().order_by('name')
    
    context = {
        'products': products,
    }
    
    return render(request, 'admin_panel/loan_products.html', context)


@login_required
@user_passes_test(is_superuser)
def create_loan_product(request):
    """Create new loan product"""
    if request.method == 'POST':
        form = LoanProductForm(request.POST)
        if form.is_valid():
            try:
                product = form.save()
                messages.success(request, f'Loan product "{product.name}" created successfully!')
                return redirect('admin_panel:loan_products')
            except Exception as e:
                messages.error(request, f'Error creating loan product: {str(e)}')
    else:
        form = LoanProductForm()
    
    context = {
        'form': form,
    }
    
    return render(request, 'admin_panel/create_loan_product.html', context)


@login_required
@user_passes_test(is_superuser)
def edit_loan_product(request, product_id):
    """Edit loan product"""
    product = get_object_or_404(LoanProduct, id=product_id)
    
    if request.method == 'POST':
        form = LoanProductForm(request.POST, instance=product)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, f'Loan product "{product.name}" updated successfully!')
                return redirect('admin_panel:loan_products')
            except Exception as e:
                messages.error(request, f'Error updating loan product: {str(e)}')
    else:
        form = LoanProductForm(instance=product)
    
    context = {
        'form': form,
        'product': product,
    }
    
    return render(request, 'admin_panel/edit_loan_product.html', context)


@login_required
@user_passes_test(is_superuser)
def system_settings(request):
    """System settings management"""
    if request.method == 'POST':
        form = SystemSettingsForm(request.POST)
        if form.is_valid():
            try:
                # Update system settings
                settings_data = form.cleaned_data
                
                # This would update system configuration
                # Implementation depends on your settings structure
                
                messages.success(request, 'System settings updated successfully!')
                return redirect('admin_panel:system_settings')
            except Exception as e:
                messages.error(request, f'Error updating system settings: {str(e)}')
    else:
        form = SystemSettingsForm()
    
    context = {
        'form': form,
    }
    
    return render(request, 'admin_panel/system_settings.html', context)


@login_required
@user_passes_test(is_superuser)
def analytics(request):
    """System analytics and reporting"""
    dashboard_service = DashboardService()
    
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
    
    # Get analytics data
    analytics_data = dashboard_service.get_analytics_data(date_from, date_to)
    
    context = {
        'analytics_data': analytics_data,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'admin_panel/analytics.html', context)


@login_required
@user_passes_test(is_superuser)
def bulk_operations(request):
    """Bulk operations interface"""
    if request.method == 'POST':
        form = BulkActionForm(request.POST)
        if form.is_valid():
            try:
                action = form.cleaned_data['action']
                target_type = form.cleaned_data['target_type']
                target_ids = form.cleaned_data['target_ids']
                
                # Process bulk action
                dashboard_service = DashboardService()
                result = dashboard_service.process_bulk_action(
                    action=action,
                    target_type=target_type,
                    target_ids=target_ids,
                    user=request.user
                )
                
                messages.success(request, f'Bulk operation completed: {result}')
                return redirect('admin_panel:bulk_operations')
            except Exception as e:
                messages.error(request, f'Error processing bulk operation: {str(e)}')
    else:
        form = BulkActionForm()
    
    context = {
        'form': form,
    }
    
    return render(request, 'admin_panel/bulk_operations.html', context)


@login_required
@user_passes_test(is_superuser)
def api_settings(request):
    """API settings and endpoints"""
    # Get API statistics
    api_stats = {
        'total_requests': 0,  # Would come from API logging
        'active_endpoints': 0,
        'error_rate': 0.0,
    }
    
    context = {
        'api_stats': api_stats,
    }
    
    return render(request, 'admin_panel/api_settings.html', context)


@login_required
@user_passes_test(is_superuser)
def system_logs(request):
    """System logs and monitoring"""
    # Get recent logs
    recent_logs = []  # Would come from logging system
    
    context = {
        'recent_logs': recent_logs,
    }
    
    return render(request, 'admin_panel/system_logs.html', context)


# AJAX endpoints
@login_required
@user_passes_test(is_superuser)
def ajax_get_statistics(request):
    """AJAX endpoint for real-time statistics"""
    dashboard_service = DashboardService()
    
    stats = dashboard_service.get_system_statistics()
    
    return JsonResponse({
        'success': True,
        'stats': stats
    })


@login_required
@user_passes_test(is_superuser)
def ajax_get_user_stats(request):
    """AJAX endpoint for user statistics"""
    user_service = UserManagementService()
    
    stats = user_service.get_user_statistics()
    
    return JsonResponse({
        'success': True,
        'stats': stats
    })


@login_required
@user_passes_test(is_superuser)
def compliance_reports(request):
    """Compliance reports dashboard"""
    compliance_service = ComplianceService()
    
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
    
    # Get compliance statistics
    stats = compliance_service.get_compliance_statistics(date_from, date_to)
    
    # Get recent reports
    recent_reports = compliance_service.get_recent_reports(limit=10)
    
    # Get compliance violations
    violations = compliance_service.get_violations(date_from, date_to)
    
    context = {
        'stats': stats,
        'recent_reports': recent_reports,
        'violations': violations,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'admin_panel/compliance_reports.html', context)


@login_required
@user_passes_test(is_superuser)
def compliance_report_detail(request, report_id):
    """View compliance report details"""
    compliance_service = ComplianceService()
    
    report = get_object_or_404(ComplianceReport, id=report_id)
    
    # Get report details
    report_details = compliance_service.get_report_details(report)
    
    context = {
        'report': report,
        'report_details': report_details,
    }
    
    return render(request, 'admin_panel/compliance_report_detail.html', context)


@login_required
@user_passes_test(is_superuser)
def create_compliance_report(request):
    """Create new compliance report"""
    if request.method == 'POST':
        form = ComplianceReportForm(request.POST)
        if form.is_valid():
            try:
                compliance_service = ComplianceService()
                report = compliance_service.create_report(
                    report_type=form.cleaned_data['report_type'],
                    title=form.cleaned_data['title'],
                    description=form.cleaned_data['description'],
                    date_from=form.cleaned_data['date_from'],
                    date_to=form.cleaned_data['date_to'],
                    created_by=request.user
                )
                
                messages.success(request, f'Compliance report "{report.title}" created successfully!')
                return redirect('admin_panel:compliance_report_detail', report_id=report.id)
                
            except Exception as e:
                messages.error(request, f'Error creating compliance report: {str(e)}')
    else:
        form = ComplianceReportForm(initial={
            'date_from': (timezone.now() - timedelta(days=30)).date(),
            'date_to': timezone.now().date()
        })
    
    return render(request, 'admin_panel/create_compliance_report.html', {'form': form})


@login_required
@user_passes_test(is_superuser)
def compliance_analytics(request):
    """Compliance analytics dashboard"""
    compliance_service = ComplianceService()
    
    # Get date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if not date_from:
        date_from = (timezone.now() - timedelta(days=90)).date()
    else:
        date_from = date.fromisoformat(date_from)
    
    if not date_to:
        date_to = timezone.now().date()
    else:
        date_to = date.fromisoformat(date_to)
    
    # Get analytics data
    analytics_data = compliance_service.get_compliance_analytics(date_from, date_to)
    
    # Get violation trends
    violation_trends = compliance_service.get_violation_trends(date_from, date_to)
    
    # Get compliance score trends
    score_trends = compliance_service.get_compliance_score_trends(date_from, date_to)
    
    context = {
        'analytics_data': analytics_data,
        'violation_trends': violation_trends,
        'score_trends': score_trends,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'admin_panel/compliance_analytics.html', context)


@login_required
@user_passes_test(is_superuser)
def compliance_violations(request):
    """View compliance violations"""
    compliance_service = ComplianceService()
    
    # Get search parameters
    search = request.GET.get('search', '')
    severity = request.GET.get('severity', '')
    status = request.GET.get('status', '')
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
    
    # Get violations
    violations = compliance_service.get_violations(
        search=search,
        severity=severity,
        status=status,
        date_from=date_from,
        date_to=date_to
    )
    
    # Pagination
    paginator = Paginator(violations, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'violations': page_obj,
        'total_violations': paginator.count,
        'filters': {
            'search': search,
            'severity': severity,
            'status': status,
            'date_from': date_from,
            'date_to': date_to,
        }
    }
    
    return render(request, 'admin_panel/compliance_violations.html', context)


@login_required
@user_passes_test(is_superuser)
def export_compliance_report(request):
    """Export compliance reports"""
    compliance_service = ComplianceService()
    
    # Get export parameters
    report_type = request.GET.get('report_type', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    format_type = request.GET.get('format', 'csv')
    
    if not date_from:
        date_from = (timezone.now() - timedelta(days=30)).date()
    else:
        date_from = date.fromisoformat(date_from)
    
    if not date_to:
        date_to = timezone.now().date()
    else:
        date_to = date.fromisoformat(date_to)
    
    try:
        # Generate export
        export_data = compliance_service.export_compliance_data(
            report_type=report_type,
            date_from=date_from,
            date_to=date_to,
            format_type=format_type
        )
        
        return export_data
        
    except Exception as e:
        messages.error(request, f'Error exporting compliance data: {str(e)}')
        return redirect('admin_panel:compliance_reports')


@login_required
@user_passes_test(is_superuser)
def run_compliance_check(request):
    """Run compliance check"""
    if request.method == 'POST':
        check_type = request.POST.get('check_type')
        
        try:
            compliance_service = ComplianceService()
            result = compliance_service.run_compliance_check(
                check_type=check_type,
                user=request.user
            )
            
            if result['success']:
                messages.success(request, f'Compliance check completed: {result["message"]}')
            else:
                messages.error(request, f'Compliance check failed: {result["message"]}')
                
        except Exception as e:
            messages.error(request, f'Error running compliance check: {str(e)}')
    
    return redirect('admin_panel:compliance_reports')
