"""
Normal views for system configuration (superuser access only)
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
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
from apps.compliance.models import ComplianceReport, AuditLog


def is_superuser(user):
    """Check if user is superuser"""
    return user.is_superuser


@login_required
@user_passes_test(is_superuser)
def system_config_dashboard(request):
    """Main system configuration dashboard"""
    # Get system statistics
    stats = {
        'system': {
            'total_users': Customer.objects.count(),
            'active_loans': Loan.objects.filter(status='ACTIVE').count(),
            'total_products': LoanProduct.objects.count(),
            'active_products': LoanProduct.objects.filter(is_active=True).count(),
        },
        'configurations': {
            'charge_configs': ChargeConfiguration.objects.count(),
            'active_charges': MonthlyCharge.objects.filter(status='PENDING').count(),
        },
        'recent_activity': {
            'recent_applications': LoanApplication.objects.order_by('-created_at')[:5].count(),
            'recent_audits': AuditLog.objects.order_by('-timestamp')[:5].count(),
            'recent_reports': ComplianceReport.objects.order_by('-generated_date')[:5].count(),
        },
    }
    
    # Get recent activity
    recent_applications = LoanApplication.objects.select_related('customer').order_by('-created_at')[:5]
    recent_audits = AuditLog.objects.select_related('user').order_by('-timestamp')[:5]
    recent_reports = ComplianceReport.objects.order_by('-generated_date')[:5]
    
    # Combine recent activity
    recent_activity = []
    
    for app in recent_applications:
        recent_activity.append({
            'type': 'application',
            'description': f'Application from {app.customer.full_name}',
            'date': app.created_at,
            'status': app.get_status_display(),
            'reference': app.id,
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
    
    for report in recent_reports:
        recent_activity.append({
            'type': 'report',
            'description': f'{report.get_report_type_display()} generated',
            'date': report.generated_date,
            'status': report.get_status_display(),
            'reference': report.id,
        })
    
    # Sort by date
    recent_activity.sort(key=lambda x: x['date'], reverse=True)
    recent_activity = recent_activity[:10]  # Show top 10
    
    context = {
        'stats': stats,
        'recent_activity': recent_activity,
    }
    
    return render(request, 'admin_panel/normal/dashboard.html', context)


@login_required
@user_passes_test(is_superuser)
def loan_products_config(request):
    """Loan products configuration"""
    products = LoanProduct.objects.all().order_by('name')
    
    # Get statistics
    stats = {
        'total_products': products.count(),
        'active_products': products.filter(is_active=True).count(),
        'total_loans': Loan.objects.count(),
        'active_loans': Loan.objects.filter(status='ACTIVE').count(),
    }
    
    context = {
        'products': products,
        'stats': stats,
        'title': 'Loan Products Configuration'
    }
    
    return render(request, 'admin_panel/normal/loan_products.html', context)


@login_required
@user_passes_test(is_superuser)
def charge_configuration(request):
    """Charge configuration management"""
    # Get current charge configurations
    charge_configs = ChargeConfiguration.objects.all().order_by('config_type')
    
    # Map charge configurations to template format
    charges = []
    for config in charge_configs:
        is_active = config.applies_to_new_loans or config.applies_to_existing_loans
        charges.append({
            'id': config.id,
            'charge_type': config.config_type,
            'get_charge_type_display': config.get_config_type_display(),
            'value': config.value,
            'description': config.description,
            'effective_from': config.effective_from,
            'effective_to': config.effective_to,
            'applies_to_new_loans': config.applies_to_new_loans,
            'applies_to_existing_loans': config.applies_to_existing_loans,
            'is_active': is_active,
            'is_required': False,
            'frequency': config.frequency,
            'get_frequency_display': config.get_frequency_display(),
            'calculation_method': config.calculation_method,
            'get_calculation_method_display': config.get_calculation_method_display(),
        })
    
    # Get monthly charges
    monthly_charges = MonthlyCharge.objects.select_related('loan').order_by('-charge_date')[:20]
    
    # Statistics
    stats = {
        'total_configs': charge_configs.count(),
        'pending_charges': MonthlyCharge.objects.filter(status='PENDING').count(),
        'applied_charges': MonthlyCharge.objects.filter(status='APPLIED').count(),
        'this_month_charges': MonthlyCharge.objects.filter(
            charge_date__gte=timezone.now().replace(day=1)
        ).count(),
    }
    
    context = {
        'charges': charges,
        'charge_configs': charge_configs,
        'monthly_charges': monthly_charges,
        'stats': stats,
        'title': 'Charge Configuration'
    }
    
    return render(request, 'admin_panel/normal/charge_configuration.html', context)


def charge_configuration_add(request):
    """Add a new charge configuration"""
    if request.method == 'POST':
        try:
            # Map template field names to model field names
            charge_type = request.POST.get('charge_type')
            calculation_method = request.POST.get('calculation_method')
            fixed_amount = request.POST.get('fixed_amount')
            percentage_rate = request.POST.get('percentage_rate')
            frequency = request.POST.get('frequency', 'ONCE')
            description = request.POST.get('description', '')
            
            # Determine value based on calculation method
            if calculation_method == 'FIXED' and fixed_amount:
                value = Decimal(fixed_amount)
            elif calculation_method == 'PERCENTAGE' and percentage_rate:
                value = Decimal(percentage_rate)
            else:
                # Default to percentage_rate if available, otherwise fixed_amount
                if percentage_rate:
                    value = Decimal(percentage_rate)
                elif fixed_amount:
                    value = Decimal(fixed_amount)
                else:
                    return JsonResponse({'success': False, 'message': 'Please provide either a fixed amount or percentage rate.'})
            
            # Map charge_type to config_type
            config_type_map = {
                'INITIATION': 'INITIATION_FEE',
                'MONTHLY': 'SERVICE_FEE',
                'INTEREST': 'INTEREST_RATE',
                'PENALTY': 'LATE_FEE_RATE',
                'PROCESSING': 'PENALTY_RATE',
                'OTHER': 'PENALTY_RATE',
            }
            config_type = config_type_map.get(charge_type, 'INTEREST_RATE')
            
            if not charge_type:
                return JsonResponse({'success': False, 'message': 'Charge type is required.'})
            
            config = ChargeConfiguration.objects.create(
                config_type=config_type,
                value=value,
                description=description,
                frequency=frequency,
                calculation_method=calculation_method or 'FIXED',
                applies_to_new_loans=True,
                applies_to_existing_loans=True,
                effective_from=date.today(),
                created_by=request.user
            )
            return JsonResponse({'success': True, 'message': 'Charge configuration created successfully.'})
        except ValueError as e:
            return JsonResponse({'success': False, 'message': f'Invalid value: {str(e)}'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    context = {
        'config_types': ChargeConfiguration.CONFIG_TYPES,
    }
    return render(request, 'admin_panel/normal/charge_configuration_form.html', context)


def charge_configuration_edit(request, config_id):
    """Edit an existing charge configuration"""
    config = get_object_or_404(ChargeConfiguration, id=config_id)
    
    if request.method == 'POST':
        try:
            print("POST data:", request.POST)
            config.config_type = request.POST.get('config_type')
            config.value = Decimal(request.POST.get('value'))
            config.description = request.POST.get('description', '')
            config.frequency = request.POST.get('frequency', 'ONCE')
            config.calculation_method = request.POST.get('calculation_method', 'FIXED')
            config.applies_to_new_loans = request.POST.get('applies_to_new_loans') == 'on'
            config.applies_to_existing_loans = request.POST.get('applies_to_existing_loans') == 'on'
            config.effective_from = date.fromisoformat(request.POST.get('effective_from')) if request.POST.get('effective_from') else date.today()
            config.effective_to = date.fromisoformat(request.POST.get('effective_to')) if request.POST.get('effective_to') else None
            config.save()
            print("Config saved successfully")
            return JsonResponse({'success': True, 'message': 'Charge configuration updated successfully.'})
        except Exception as e:
            print(f"Error saving config: {e}")
            return JsonResponse({'success': False, 'message': str(e)})
    
    context = {
        'config': config,
        'config_types': ChargeConfiguration.CONFIG_TYPES,
    }
    return render(request, 'admin_panel/normal/charge_configuration_form.html', context)


def charge_configuration_delete(request, config_id):
    """Delete a charge configuration"""
    config = get_object_or_404(ChargeConfiguration, id=config_id)
    
    if request.method == 'POST':
        try:
            config.delete()
            return JsonResponse({'success': True, 'message': 'Charge configuration deleted successfully.'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


def charge_configuration_toggle(request, config_id):
    """Toggle charge configuration active status"""
    config = get_object_or_404(ChargeConfiguration, id=config_id)
    
    if request.method == 'POST':
        try:
            # Determine current active state
            is_active = config.applies_to_new_loans or config.applies_to_existing_loans
            
            # Toggle: if active, set both to False; if inactive, set both to True
            if is_active:
                config.applies_to_new_loans = False
                config.applies_to_existing_loans = False
            else:
                config.applies_to_new_loans = True
                config.applies_to_existing_loans = True
            
            config.save()
            return JsonResponse({'success': True, 'message': 'Charge configuration status updated successfully.'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
@user_passes_test(is_superuser)
def system_settings_normal(request):
    """System settings management"""
    # Get current system settings
    from django.conf import settings
    
    system_settings = {
        'debug': getattr(settings, 'DEBUG', False),
        'allowed_hosts': getattr(settings, 'ALLOWED_HOSTS', []),
        'static_url': getattr(settings, 'STATIC_URL', '/static/'),
        'media_url': getattr(settings, 'MEDIA_URL', '/media/'),
        'timezone': getattr(settings, 'TIME_ZONE', 'UTC'),
        'language_code': getattr(settings, 'LANGUAGE_CODE', 'en-us'),
    }
    
    # Database settings
    db_settings = {
        'engine': getattr(settings, 'DATABASES', {}).get('default', {}).get('ENGINE', 'unknown'),
        'name': getattr(settings, 'DATABASES', {}).get('default', {}).get('NAME', 'unknown'),
    }
    
    # Security settings
    security_settings = {
        'secret_key_configured': bool(getattr(settings, 'SECRET_KEY', '')),
        'session_cookie_secure': getattr(settings, 'SESSION_COOKIE_SECURE', False),
        'csrf_cookie_secure': getattr(settings, 'CSRF_COOKIE_SECURE', False),
    }
    
    context = {
        'system_settings': system_settings,
        'db_settings': db_settings,
        'security_settings': security_settings,
        'title': 'System Settings'
    }
    
    return render(request, 'admin_panel/normal/system_settings.html', context)


@login_required
@user_passes_test(is_superuser)
def user_management_normal(request):
    """User management interface"""
    from django.contrib.auth.models import User, Group, Permission

    # Get user statistics
    stats = {
        'total_users': User.objects.count(),
        'active_users': User.objects.filter(is_active=True).count(),
        'staff_users': User.objects.filter(is_staff=True).count(),
        'superusers': User.objects.filter(is_superuser=True).count(),
        'new_users_this_month': User.objects.filter(
            date_joined__gte=timezone.now() - timedelta(days=30)
        ).count(),
    }

    # Get recent users
    recent_users = User.objects.order_by('-date_joined')[:10]

    # Get groups and permissions
    groups = Group.objects.all().order_by('name')
    permissions = Permission.objects.all().order_by('content_type__app_label', 'codename')

    context = {
        'users': recent_users,
        'groups': groups,
        'permissions': permissions,
        'stats': stats,
        'title': 'User Management'
    }

    return render(request, 'admin_panel/normal/user_management.html', context)


@login_required
@user_passes_test(is_superuser)
def edit_user_normal(request, user_id):
    """Edit user details"""
    from django.contrib.auth.models import User
    from .forms import UserEditForm

    user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        form = UserEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, f'User {user.username} updated successfully')
            return redirect('admin_panel:normal_user_management')
        else:
            messages.error(request, 'Please correct the errors below')
    else:
        form = UserEditForm(instance=user)

    context = {
        'form': form,
        'user': user,
        'title': f'Edit User - {user.username}'
    }

    return render(request, 'admin_panel/normal/user_edit.html', context)


@login_required
@user_passes_test(is_superuser)
def reset_user_password(request, user_id):
    """Reset user password"""
    from django.contrib.auth.models import User

    user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')

        if not new_password or not confirm_password:
            messages.error(request, 'Please provide both password fields')
        elif new_password != confirm_password:
            messages.error(request, 'Passwords do not match')
        elif len(new_password) < 8:
            messages.error(request, 'Password must be at least 8 characters long')
        else:
            user.set_password(new_password)
            user.save()
            messages.success(request, f'Password for {user.username} has been reset successfully')
            return redirect('admin_panel:normal_user_management')

    context = {
        'user': user,
        'title': f'Reset Password - {user.username}'
    }

    return render(request, 'admin_panel/normal/user_reset_password.html', context)


@login_required
@user_passes_test(is_superuser)
def api_configuration(request):
    """API configuration and endpoints"""
    # Get API configuration
    from django.conf import settings
    
    api_settings = {
        'rest_framework': getattr(settings, 'REST_FRAMEWORK', {}),
        'cors_origins': getattr(settings, 'CORS_ALLOWED_ORIGINS', []),
        'cors_methods': getattr(settings, 'CORS_ALLOW_ALL_ORIGINS', False),
    }
    
    # Get API endpoints
    from django.urls import get_resolver
    resolver = get_resolver()
    api_endpoints = []
    
    for pattern in resolver.url_patterns:
        if hasattr(pattern, 'url_patterns'):
            for sub_pattern in pattern.url_patterns:
                if hasattr(sub_pattern, 'pattern'):
                    api_endpoints.append(str(sub_pattern.pattern))
    
    context = {
        'api_settings': api_settings,
        'api_endpoints': api_endpoints,
        'title': 'API Configuration'
    }
    
    return render(request, 'admin_panel/normal/api_configuration.html', context)


@login_required
@user_passes_test(is_superuser)
def system_logs_normal(request):
    """System logs and monitoring"""
    # Get recent logs from different sources
    from apps.compliance.models import AuditLog
    from apps.payments.models import APIConnectorLog
    
    # Get audit logs
    audit_logs = AuditLog.objects.select_related('user').order_by('-timestamp')[:50]
    
    # Get API connector logs if available
    api_logs = []
    try:
        api_logs = APIConnectorLog.objects.select_related('source').order_by('-created_at')[:50]
    except:
        pass
    
    # Statistics
    stats = {
        'total_audit_logs': AuditLog.objects.count(),
        'today_audit_logs': AuditLog.objects.filter(
            timestamp__date=timezone.now().date()
        ).count(),
        'total_api_logs': len(api_logs),
        'today_api_logs': len([log for log in api_logs if log.created_at.date() == timezone.now().date()]),
    }
    
    context = {
        'audit_logs': audit_logs,
        'api_logs': api_logs,
        'stats': stats,
        'title': 'System Logs'
    }
    
    return render(request, 'admin_panel/normal/system_logs.html', context)


@login_required
@user_passes_test(is_superuser)
def backup_configuration(request):
    """Backup and restore configuration"""
    # Get backup information
    import os
    from django.conf import settings
    
    # Database backup info
    db_path = getattr(settings, 'DATABASES', {}).get('default', {}).get('NAME', '')
    backup_dir = os.path.join(settings.BASE_DIR, 'backups')
    
    # Check if backup directory exists
    backup_dir_exists = os.path.exists(backup_dir)
    
    # Get recent backups if they exist
    recent_backups = []
    if backup_dir_exists:
        try:
            backup_files = [f for f in os.listdir(backup_dir) if f.endswith('.sql') or f.endswith('.json')]
            backup_files.sort(reverse=True)
            recent_backups = backup_files[:10]  # Show last 10
        except:
            pass
    
    # Media backup info
    media_path = getattr(settings, 'MEDIA_ROOT', '')
    media_size = 0
    if os.path.exists(media_path):
        import shutil
        media_size = shutil.disk_usage(media_path)[0]  # Get total size in bytes
    
    context = {
        'backup_info': {
            'db_path': db_path,
            'backup_dir': backup_dir,
            'backup_dir_exists': backup_dir_exists,
            'recent_backups': recent_backups,
            'media_path': media_path,
            'media_size': media_size,
        },
        'title': 'Backup Configuration'
    }
    
    return render(request, 'admin_panel/normal/backup_configuration.html', context)


# AJAX endpoints
@login_required
@user_passes_test(is_superuser)
def ajax_system_stats(request):
    """AJAX endpoint for system statistics"""
    # Get system statistics
    stats = {
        'users': {
            'total': Customer.objects.count(),
            'active': Loan.objects.filter(status='ACTIVE').count(),
        },
        'loans': {
            'total': Loan.objects.count(),
            'active': Loan.objects.filter(status='ACTIVE').count(),
            'pending': Loan.objects.filter(status='PENDING_DISBURSEMENT').count(),
        },
        'payments': {
            'total': Payment.objects.count(),
            'today': Payment.objects.filter(
                payment_date__date=timezone.now().date()
            ).count(),
        },
        'compliance': {
            'reports': ComplianceReport.objects.count(),
            'audits': AuditLog.objects.count(),
        },
    }
    
    return JsonResponse({
        'success': True,
        'stats': stats
    })


@login_required
@user_passes_test(is_superuser)
@require_POST
def toggle_system_setting(request):
    """Toggle system setting via AJAX"""
    setting_name = request.POST.get('setting_name')
    setting_value = request.POST.get('setting_value') == 'true'
    
    try:
        # This would update actual system configuration
        # For now, just return success
        return JsonResponse({
            'success': True,
            'message': f'Setting {setting_name} updated to {setting_value}'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error updating setting: {str(e)}'
        })
