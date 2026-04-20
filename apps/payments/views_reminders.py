"""
Views for payment reminder management
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q, Count
from datetime import date, timedelta

from .models_reminders import PaymentReminder, ReminderTemplate, ReminderConfiguration, ReminderLog
from .services_reminders import PaymentReminderService
from apps.loans.models import Loan
from apps.customers.models import Customer


def is_staff_user(user):
    """Check if user is staff or admin"""
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def reminder_dashboard(request):
    """Payment reminder dashboard"""
    service = PaymentReminderService()
    
    # Get statistics
    stats = service.get_reminder_statistics()
    
    # Get recent reminders
    recent_reminders = PaymentReminder.objects.select_related(
        'loan', 'customer'
    ).order_by('-created_at')[:10]
    
    # Get pending reminders count
    pending_count = PaymentReminder.objects.filter(status='PENDING').count()
    
    # Get failed reminders count
    failed_count = PaymentReminder.objects.filter(status='FAILED').count()
    
    context = {
        'stats': stats,
        'recent_reminders': recent_reminders,
        'pending_count': pending_count,
        'failed_count': failed_count,
    }
    
    return render(request, 'payments/reminders/reminder_dashboard.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def reminder_list(request):
    """List all payment reminders"""
    # Get filters
    status = request.GET.get('status', '')
    reminder_type = request.GET.get('type', '')
    channel = request.GET.get('channel', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    search = request.GET.get('search', '')
    
    # Build queryset
    queryset = PaymentReminder.objects.select_related('loan', 'customer')
    
    # Apply filters
    if status:
        queryset = queryset.filter(status=status)
    
    if reminder_type:
        queryset = queryset.filter(reminder_type=reminder_type)
    
    if channel:
        queryset = queryset.filter(channel=channel)
    
    if date_from:
        try:
            date_from_obj = date.fromisoformat(date_from)
            queryset = queryset.filter(scheduled_date__date__gte=date_from_obj)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to_obj = date.fromisoformat(date_to)
            queryset = queryset.filter(scheduled_date__date__lte=date_to_obj)
        except ValueError:
            pass
    
    if search:
        queryset = queryset.filter(
            Q(customer__full_name__icontains=search) |
            Q(loan__id__icontains=search) |
            Q(subject__icontains=search) |
            Q(reference_number__icontains=search)
        )
    
    # Order by scheduled date
    queryset = queryset.order_by('-scheduled_date')
    
    # Pagination
    paginator = Paginator(queryset, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'reminders': page_obj,
        'total_reminders': paginator.count,
        'filters': {
            'status': status,
            'type': reminder_type,
            'channel': channel,
            'date_from': date_from,
            'date_to': date_to,
            'search': search,
        }
    }
    
    return render(request, 'payments/reminders/reminder_list.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def reminder_detail(request, reminder_id):
    """View reminder details"""
    reminder = get_object_or_404(
        PaymentReminder.objects.select_related('loan', 'customer'),
        id=reminder_id
    )
    
    # Get reminder logs
    logs = ReminderLog.objects.filter(reminder=reminder).order_by('-timestamp')
    
    context = {
        'reminder': reminder,
        'logs': logs,
    }
    
    return render(request, 'payments/reminders/reminder_detail.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def create_manual_reminder(request):
    """Create manual reminder"""
    if request.method == 'POST':
        loan_id = request.POST.get('loan_id')
        reminder_type = request.POST.get('reminder_type')
        channel = request.POST.get('channel')
        message = request.POST.get('message', '')
        
        if not loan_id or not reminder_type or not channel:
            messages.error(request, 'Loan, reminder type, and channel are required')
            return redirect('payments_reminders:reminder_list')
        
        service = PaymentReminderService()
        result = service.create_manual_reminder(loan_id, reminder_type, channel, message)
        
        if result['success']:
            messages.success(request, 'Manual reminder created successfully')
        else:
            messages.error(request, f'Error creating reminder: {result["error"]}')
        
        return redirect('payments_reminders:reminder_list')
    
    # Get active loans for dropdown
    active_loans = Loan.objects.filter(
        status__in=['ACTIVE', 'ARREARS']
    ).select_related('customer').order_by('-created_at')
    
    context = {
        'active_loans': active_loans,
        'reminder_types': PaymentReminder.REMINDER_TYPES,
        'channels': PaymentReminder.CHANNELS,
    }
    
    return render(request, 'payments/reminders/create_manual_reminder.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
@require_POST
def cancel_reminder(request, reminder_id):
    """Cancel a pending reminder"""
    service = PaymentReminderService()
    result = service.cancel_reminder(reminder_id)
    
    if result['success']:
        messages.success(request, 'Reminder cancelled successfully')
    else:
        messages.error(request, f'Error cancelling reminder: {result["error"]}')
    
    return redirect('payments_reminders:reminder_detail', reminder_id)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def template_list(request):
    """List reminder templates"""
    templates = ReminderTemplate.objects.all().order_by('reminder_type', 'channel')
    
    context = {
        'templates': templates,
    }
    
    return render(request, 'payments/reminders/template_list.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def create_template(request):
    """Create reminder template"""
    if request.method == 'POST':
        name = request.POST.get('name')
        reminder_type = request.POST.get('reminder_type')
        channel = request.POST.get('channel')
        subject_template = request.POST.get('subject_template')
        message_template = request.POST.get('message_template')
        is_active = request.POST.get('is_active', False)
        days_before_due = request.POST.get('days_before_due', 3)
        days_after_due = request.POST.get('days_after_due', 0)
        
        if not all([name, reminder_type, channel, subject_template, message_template]):
            messages.error(request, 'All required fields must be filled')
            return redirect('payments_reminders:template_list')
        
        try:
            template = ReminderTemplate.objects.create(
                name=name,
                reminder_type=reminder_type,
                channel=channel,
                subject_template=subject_template,
                message_template=message_template,
                is_active=is_active,
                days_before_due=days_before_due,
                days_after_due=days_after_due,
                created_by=request.user
            )
            
            messages.success(request, f'Template "{template.name}" created successfully')
            return redirect('payments_reminders:template_list')
            
        except Exception as e:
            messages.error(request, f'Error creating template: {str(e)}')
    
    context = {
        'reminder_types': ReminderTemplate.REMINDER_TYPES,
        'channels': ReminderTemplate.CHANNELS,
    }
    
    return render(request, 'payments/reminders/create_template.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def edit_template(request, template_id):
    """Edit reminder template"""
    template = get_object_or_404(ReminderTemplate, id=template_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        reminder_type = request.POST.get('reminder_type')
        channel = request.POST.get('channel')
        subject_template = request.POST.get('subject_template')
        message_template = request.POST.get('message_template')
        is_active = request.POST.get('is_active', False)
        days_before_due = request.POST.get('days_before_due', 3)
        days_after_due = request.POST.get('days_after_due', 0)
        
        if not all([name, reminder_type, channel, subject_template, message_template]):
            messages.error(request, 'All required fields must be filled')
            return redirect('payments_reminders:edit_template', template_id)
        
        try:
            template.name = name
            template.reminder_type = reminder_type
            template.channel = channel
            template.subject_template = subject_template
            template.message_template = message_template
            template.is_active = is_active
            template.days_before_due = days_before_due
            template.days_after_due = days_after_due
            template.save()
            
            messages.success(request, f'Template "{template.name}" updated successfully')
            return redirect('payments_reminders:template_list')
            
        except Exception as e:
            messages.error(request, f'Error updating template: {str(e)}')
    
    context = {
        'template': template,
        'reminder_types': ReminderTemplate.REMINDER_TYPES,
        'channels': ReminderTemplate.CHANNELS,
    }
    
    return render(request, 'payments/reminders/edit_template.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def configuration(request):
    """Manage reminder configuration"""
    config = ReminderConfiguration.objects.first()
    
    if not config:
        config = ReminderConfiguration.objects.create(
            name='Default Configuration',
            created_by=request.user
        )
    
    if request.method == 'POST':
        # Update configuration
        config.enable_reminders = request.POST.get('enable_reminders', False)
        config.enable_sms = request.POST.get('enable_sms', False)
        config.enable_email = request.POST.get('enable_email', False)
        config.enable_whatsapp = request.POST.get('enable_whatsapp', False)
        config.upcoming_reminder_days = int(request.POST.get('upcoming_reminder_days', 3))
        config.due_today_reminder = request.POST.get('due_today_reminder', False)
        config.overdue_reminder_frequency = int(request.POST.get('overdue_reminder_frequency', 7))
        config.final_notice_days = int(request.POST.get('final_notice_days', 30))
        config.send_during_business_hours = request.POST.get('send_during_business_hours', False)
        config.business_hours_start = request.POST.get('business_hours_start', '09:00')
        config.business_hours_end = request.POST.get('business_hours_end', '17:00')
        config.send_on_weekends = request.POST.get('send_on_weekends', False)
        config.max_retry_attempts = int(request.POST.get('max_retry_attempts', 3))
        config.retry_delay_minutes = int(request.POST.get('retry_delay_minutes', 60))
        config.max_reminders_per_hour = int(request.POST.get('max_reminders_per_hour', 100))
        config.company_name = request.POST.get('company_name', 'Lesedi Cash')
        config.company_phone = request.POST.get('company_phone', '+27 12 345 6789')
        config.company_email = request.POST.get('company_email', 'support@lesedicash.co.za')
        config.company_website = request.POST.get('company_website', '')
        config.payment_portal_url = request.POST.get('payment_portal_url', 'https://portal.lesedicash.co.za/pay')
        config.is_active = request.POST.get('is_active', False)
        
        try:
            config.save()
            messages.success(request, 'Configuration updated successfully')
        except Exception as e:
            messages.error(request, f'Error updating configuration: {str(e)}')
    
    context = {
        'config': config,
    }
    
    return render(request, 'payments/reminders/configuration.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def process_reminders(request):
    """Process reminders (generate and send)"""
    if request.method == 'POST':
        action = request.POST.get('action')
        target_date = request.POST.get('target_date')
        
        service = PaymentReminderService()
        
        if action == 'generate':
            if target_date:
                try:
                    target_date_obj = date.fromisoformat(target_date)
                    count = service.generate_reminders(target_date_obj)
                    messages.success(request, f'Generated {count} reminders for {target_date}')
                except ValueError:
                    messages.error(request, 'Invalid date format')
            else:
                count = service.generate_reminders()
                messages.success(request, f'Generated {count} reminders')
        
        elif action == 'send':
            result = service.send_pending_reminders()
            messages.success(request, f'Sent {result["sent"]} reminders, {result["failed"]} failed')
        
        elif action == 'retry':
            count = service.retry_failed_reminders()
            messages.success(request, f'Retried {count} failed reminders')
        
        return redirect('payments_reminders:reminder_dashboard')
    
    context = {
        'today': timezone.now().date(),
    }
    
    return render(request, 'payments/reminders/process_reminders.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def reminder_analytics(request):
    """Reminder analytics and reporting"""
    service = PaymentReminderService()
    
    # Get date range
    date_from = request.GET.get('date_from', (timezone.now() - timedelta(days=30)).date())
    date_to = request.GET.get('date_to', timezone.now().date())
    
    if isinstance(date_from, str):
        try:
            date_from = date.fromisoformat(date_from)
        except ValueError:
            date_from = (timezone.now() - timedelta(days=30)).date()
    
    if isinstance(date_to, str):
        try:
            date_to = date.fromisoformat(date_to)
        except ValueError:
            date_to = timezone.now().date()
    
    # Get statistics
    stats = service.get_reminder_statistics(date_from, date_to)
    
    # Get daily trends
    daily_stats = []
    current_date = date_from
    while current_date <= date_to:
        day_stats = {
            'date': current_date,
            'generated': PaymentReminder.objects.filter(
                created_at__date=current_date
            ).count(),
            'sent': PaymentReminder.objects.filter(
                sent_at__date=current_date
            ).count(),
            'failed': PaymentReminder.objects.filter(
                created_at__date=current_date,
                status='FAILED'
            ).count(),
        }
        daily_stats.append(day_stats)
        current_date += timedelta(days=1)
    
    context = {
        'stats': stats,
        'daily_stats': daily_stats,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'payments/reminders/analytics.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def customer_reminders(request, customer_id):
    """View reminders for a specific customer"""
    customer = get_object_or_404(Customer, id=customer_id)
    
    # Get customer's reminders
    reminders = PaymentReminder.objects.filter(
        customer=customer
    ).select_related('loan').order_by('-scheduled_date')
    
    # Pagination
    paginator = Paginator(reminders, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'customer': customer,
        'reminders': page_obj,
        'total_reminders': paginator.count,
    }
    
    return render(request, 'payments/reminders/customer_reminders.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def loan_reminders(request, loan_id):
    """View reminders for a specific loan"""
    loan = get_object_or_404(Loan.objects.select_related('customer'), id=loan_id)
    
    # Get loan's reminders
    reminders = PaymentReminder.objects.filter(
        loan=loan
    ).order_by('-scheduled_date')
    
    context = {
        'loan': loan,
        'reminders': reminders,
    }
    
    return render(request, 'payments/reminders/loan_reminders.html', context)
