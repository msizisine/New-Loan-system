"""
Admin views for payments management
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

from .models import (
    PaymentMethod, Disbursement, PaymentSchedule, Payment, Refund,
    RepaymentSource, RepaymentBatch, RepaymentImport, APIConnectorLog
)
from apps.loans.models import Loan


def is_superuser(user):
    """Check if user is superuser"""
    return user.is_superuser


@login_required
@user_passes_test(is_superuser)
def payments_dashboard(request):
    """Main payments dashboard for admin"""
    # Get payment statistics
    today = timezone.now().date()
    month_start = today.replace(day=1)
    
    stats = {
        'payments': {
            'total': Payment.objects.count(),
            'today': Payment.objects.filter(payment_date__date=today).count(),
            'this_month': Payment.objects.filter(payment_date__gte=month_start).count(),
            'total_amount': Payment.objects.aggregate(
                total=Sum('amount')
            )['total'] or 0,
            'this_month_amount': Payment.objects.filter(
                payment_date__gte=month_start
            ).aggregate(total=Sum('amount'))['total'] or 0,
        },
        'disbursements': {
            'total': Disbursement.objects.count(),
            'pending': Disbursement.objects.filter(status='PENDING').count(),
            'completed': Disbursement.objects.filter(status='COMPLETED').count(),
            'total_amount': Disbursement.objects.aggregate(
                total=Sum('amount')
            )['total'] or 0,
        },
        'refunds': {
            'total': Refund.objects.count(),
            'pending': Refund.objects.filter(status='PENDING').count(),
            'completed': Refund.objects.filter(status='COMPLETED').count(),
            'total_amount': Refund.objects.aggregate(
                total=Sum('amount')
            )['total'] or 0,
        },
        'payment_methods': {
            'total': PaymentMethod.objects.count(),
            'active': PaymentMethod.objects.filter(is_active=True).count(),
        },
    }
    
    # Get recent activity
    recent_payments = Payment.objects.select_related(
        'loan__customer', 'payment_method'
    ).order_by('-payment_date')[:10]
    
    recent_disbursements = Disbursement.objects.select_related(
        'loan__customer', 'payment_method'
    ).order_by('-requested_date')[:10]
    
    # Combine and sort recent activity
    recent_activity = []
    
    for payment in recent_payments:
        recent_activity.append({
            'type': 'payment',
            'description': f'Payment from {payment.loan.customer.full_name}',
            'amount': payment.amount,
            'date': payment.payment_date,
            'status': payment.get_status_display(),
            'reference': payment.reference_number,
        })
    
    for disbursement in recent_disbursements:
        recent_activity.append({
            'type': 'disbursement',
            'description': f'Disbursement to {disbursement.loan.customer.full_name}',
            'amount': disbursement.amount,
            'date': disbursement.requested_date,
            'status': disbursement.get_status_display(),
            'reference': disbursement.reference_number,
        })
    
    # Sort by date
    recent_activity.sort(key=lambda x: x['date'], reverse=True)
    recent_activity = recent_activity[:15]  # Show top 15
    
    context = {
        'stats': stats,
        'recent_activity': recent_activity,
    }
    
    return render(request, 'payments/admin/dashboard.html', context)


@login_required
@user_passes_test(is_superuser)
def payment_methods_list(request):
    """List all payment methods"""
    payment_methods = PaymentMethod.objects.all().order_by('name')
    
    context = {
        'payment_methods': payment_methods,
        'title': 'Payment Methods'
    }
    
    return render(request, 'payments/admin/payment_methods.html', context)


@login_required
@user_passes_test(is_superuser)
def payments_list(request):
    """List all payments with filtering"""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    payment_method = request.GET.get('payment_method', '')
    
    # Base queryset
    payments = Payment.objects.select_related(
        'loan__customer', 'payment_method', 'processed_by'
    ).order_by('-payment_date')
    
    # Apply filters
    if status_filter:
        payments = payments.filter(status=status_filter)
    
    if search_query:
        payments = payments.filter(
            Q(reference_number__icontains=search_query) |
            Q(loan__customer__first_name__icontains=search_query) |
            Q(loan__customer__last_name__icontains=search_query) |
            Q(loan__customer__account_number__icontains=search_query)
        )
    
    if payment_method:
        payments = payments.filter(payment_method__id=payment_method)
    
    if date_from:
        try:
            date_from = date.fromisoformat(date_from)
            payments = payments.filter(payment_date__date__gte=date_from)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to = date.fromisoformat(date_to)
            payments = payments.filter(payment_date__date__lte=date_to)
        except ValueError:
            pass
    
    # Pagination
    paginator = Paginator(payments, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get payment methods for filter dropdown
    payment_methods = PaymentMethod.objects.filter(is_active=True).order_by('name')
    
    context = {
        'payments': page_obj,
        'total_payments': paginator.count,
        'payment_methods': payment_methods,
        'filters': {
            'status': status_filter,
            'search': search_query,
            'date_from': date_from,
            'date_to': date_to,
            'payment_method': payment_method,
        },
        'title': 'Payments'
    }
    
    return render(request, 'payments/admin/payments_list.html', context)


@login_required
@user_passes_test(is_superuser)
def disbursements_list(request):
    """List all disbursements with filtering"""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Base queryset
    disbursements = Disbursement.objects.select_related(
        'loan__customer', 'payment_method', 'processed_by'
    ).order_by('-requested_date')
    
    # Apply filters
    if status_filter:
        disbursements = disbursements.filter(status=status_filter)
    
    if search_query:
        disbursements = disbursements.filter(
            Q(reference_number__icontains=search_query) |
            Q(loan__customer__first_name__icontains=search_query) |
            Q(loan__customer__last_name__icontains=search_query) |
            Q(loan__customer__account_number__icontains=search_query)
        )
    
    if date_from:
        try:
            date_from = date.fromisoformat(date_from)
            disbursements = disbursements.filter(requested_date__date__gte=date_from)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to = date.fromisoformat(date_to)
            disbursements = disbursements.filter(requested_date__date__lte=date_to)
        except ValueError:
            pass
    
    # Pagination
    paginator = Paginator(disbursements, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'disbursements': page_obj,
        'total_disbursements': paginator.count,
        'filters': {
            'status': status_filter,
            'search': search_query,
            'date_from': date_from,
            'date_to': date_to,
        },
        'title': 'Disbursements'
    }
    
    return render(request, 'payments/admin/disbursements_list.html', context)


@login_required
@user_passes_test(is_superuser)
def refunds_list(request):
    """List all refunds with filtering"""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Base queryset
    refunds = Refund.objects.select_related(
        'payment__loan__customer', 'refund_method', 'requested_by', 'processed_by'
    ).order_by('-requested_date')
    
    # Apply filters
    if status_filter:
        refunds = refunds.filter(status=status_filter)
    
    if search_query:
        refunds = refunds.filter(
            Q(reference_number__icontains=search_query) |
            Q(payment__loan__customer__first_name__icontains=search_query) |
            Q(payment__loan__customer__last_name__icontains=search_query) |
            Q(payment__reference_number__icontains=search_query)
        )
    
    if date_from:
        try:
            date_from = date.fromisoformat(date_from)
            refunds = refunds.filter(requested_date__date__gte=date_from)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to = date.fromisoformat(date_to)
            refunds = refunds.filter(requested_date__date__lte=date_to)
        except ValueError:
            pass
    
    # Pagination
    paginator = Paginator(refunds, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'refunds': page_obj,
        'total_refunds': paginator.count,
        'filters': {
            'status': status_filter,
            'search': search_query,
            'date_from': date_from,
            'date_to': date_to,
        },
        'title': 'Refunds'
    }
    
    return render(request, 'payments/admin/refunds_list.html', context)


@login_required
@user_passes_test(is_superuser)
def payment_schedules_list(request):
    """List payment schedules with filtering"""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Base queryset
    schedules = PaymentSchedule.objects.select_related(
        'loan__customer'
    ).order_by('due_date')
    
    # Apply filters
    if status_filter == 'paid':
        schedules = schedules.filter(is_paid=True)
    elif status_filter == 'unpaid':
        schedules = schedules.filter(is_paid=False)
    elif status_filter == 'overdue':
        schedules = schedules.filter(
            is_paid=False,
            due_date__lt=timezone.now().date()
        )
    
    if search_query:
        schedules = schedules.filter(
            Q(loan__customer__first_name__icontains=search_query) |
            Q(loan__customer__last_name__icontains=search_query) |
            Q(loan__customer__account_number__icontains=search_query) |
            Q(loan__reference_number__icontains=search_query)
        )
    
    if date_from:
        try:
            date_from = date.fromisoformat(date_from)
            schedules = schedules.filter(due_date__gte=date_from)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to = date.fromisoformat(date_to)
            schedules = schedules.filter(due_date__lte=date_to)
        except ValueError:
            pass
    
    # Pagination
    paginator = Paginator(schedules, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'schedules': page_obj,
        'total_schedules': paginator.count,
        'filters': {
            'status': status_filter,
            'search': search_query,
            'date_from': date_from,
            'date_to': date_to,
        },
        'title': 'Payment Schedules'
    }
    
    return render(request, 'payments/admin/schedules_list.html', context)


@login_required
@user_passes_test(is_superuser)
def repayment_sources_list(request):
    """List repayment sources and API connectors"""
    sources = RepaymentSource.objects.all().order_by('name')
    
    context = {
        'sources': sources,
        'title': 'Repayment Sources'
    }
    
    return render(request, 'payments/admin/repayment_sources.html', context)


@login_required
@user_passes_test(is_superuser)
def repayment_batches_list(request):
    """List repayment batches"""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    source_filter = request.GET.get('source', '')
    
    # Base queryset
    batches = RepaymentBatch.objects.select_related(
        'source', 'processed_by'
    ).order_by('-created_at')
    
    # Apply filters
    if status_filter:
        batches = batches.filter(status=status_filter)
    
    if source_filter:
        batches = batches.filter(source__id=source_filter)
    
    # Pagination
    paginator = Paginator(batches, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get sources for filter dropdown
    sources = RepaymentSource.objects.all().order_by('name')
    
    context = {
        'batches': page_obj,
        'total_batches': paginator.count,
        'sources': sources,
        'filters': {
            'status': status_filter,
            'source': source_filter,
        },
        'title': 'Repayment Batches'
    }
    
    return render(request, 'payments/admin/repayment_batches.html', context)


@login_required
@user_passes_test(is_superuser)
def api_connector_logs(request):
    """List API connector logs"""
    # Get filter parameters
    source_filter = request.GET.get('source', '')
    action_filter = request.GET.get('action', '')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Base queryset
    logs = APIConnectorLog.objects.select_related(
        'source'
    ).order_by('-created_at')
    
    # Apply filters
    if source_filter:
        logs = logs.filter(source__id=source_filter)
    
    if action_filter:
        logs = logs.filter(action_type=action_filter)
    
    if date_from:
        try:
            date_from = date.fromisoformat(date_from)
            logs = logs.filter(created_at__date__gte=date_from)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to = date.fromisoformat(date_to)
            logs = logs.filter(created_at__date__lte=date_to)
        except ValueError:
            pass
    
    # Pagination
    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get sources for filter dropdown
    sources = RepaymentSource.objects.all().order_by('name')
    
    context = {
        'logs': page_obj,
        'total_logs': paginator.count,
        'sources': sources,
        'filters': {
            'source': source_filter,
            'action': action_filter,
            'date_from': date_from,
            'date_to': date_to,
        },
        'title': 'API Connector Logs'
    }
    
    return render(request, 'payments/admin/api_logs.html', context)


@login_required
@user_passes_test(is_superuser)
def payment_detail(request, payment_id):
    """View payment details"""
    payment = get_object_or_404(
        Payment.objects.select_related(
            'loan__customer', 'payment_method', 'payment_schedule', 'processed_by'
        ),
        id=payment_id
    )
    
    context = {
        'payment': payment,
        'title': f'Payment Details - {payment.reference_number}'
    }
    
    return render(request, 'payments/admin/payment_detail.html', context)


@login_required
@user_passes_test(is_superuser)
def disbursement_detail(request, disbursement_id):
    """View disbursement details"""
    disbursement = get_object_or_404(
        Disbursement.objects.select_related(
            'loan__customer', 'payment_method', 'processed_by'
        ),
        id=disbursement_id
    )
    
    context = {
        'disbursement': disbursement,
        'title': f'Disbursement Details - {disbursement.reference_number}'
    }
    
    return render(request, 'payments/admin/disbursement_detail.html', context)


# AJAX endpoints
@login_required
@user_passes_test(is_superuser)
def ajax_payment_stats(request):
    """AJAX endpoint for payment statistics"""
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
        'payments': {
            'total': Payment.objects.filter(
                payment_date__date__gte=date_from,
                payment_date__date__lte=date_to
            ).count(),
            'total_amount': Payment.objects.filter(
                payment_date__date__gte=date_from,
                payment_date__date__lte=date_to
            ).aggregate(total=Sum('amount'))['total'] or 0,
        },
        'disbursements': {
            'total': Disbursement.objects.filter(
                requested_date__date__gte=date_from,
                requested_date__date__lte=date_to
            ).count(),
            'total_amount': Disbursement.objects.filter(
                requested_date__date__gte=date_from,
                requested_date__date__lte=date_to
            ).aggregate(total=Sum('amount'))['total'] or 0,
        },
    }
    
    return JsonResponse({
        'success': True,
        'stats': stats
    })
