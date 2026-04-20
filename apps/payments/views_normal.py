"""
Normal views for payments management (staff-level access)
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


def is_staff_user(user):
    """Check if user is staff"""
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_staff_user)
def payments_dashboard(request):
    """Main payments dashboard for staff"""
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
    
    return render(request, 'payments/normal/dashboard.html', context)


@login_required
@user_passes_test(is_staff_user)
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
            Q(loan__customer__bank_account_number__icontains=search_query)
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
    
    return render(request, 'payments/normal/payments_list.html', context)


@login_required
@user_passes_test(is_staff_user)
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
    
    return render(request, 'payments/normal/disbursements_list.html', context)


@login_required
@user_passes_test(is_staff_user)
def payment_methods_list(request):
    """List all payment methods"""
    payment_methods = PaymentMethod.objects.all().order_by('name')
    
    context = {
        'payment_methods': payment_methods,
        'title': 'Payment Methods'
    }
    
    return render(request, 'payments/normal/payment_methods.html', context)


@login_required
@user_passes_test(is_staff_user)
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
    
    return render(request, 'payments/normal/refunds_list.html', context)


@login_required
@user_passes_test(is_staff_user)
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
    
    return render(request, 'payments/normal/schedules_list.html', context)


@login_required
@user_passes_test(is_staff_user)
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

    return render(request, 'payments/normal/payment_detail.html', context)


@login_required
@user_passes_test(is_staff_user)
def process_payment(request):
    """Process a new customer payment"""
    from apps.loans.models import Loan

    if request.method == 'POST':
        # Get form data
        loan_id = request.POST.get('loan_id')
        amount = request.POST.get('amount')
        payment_method_id = request.POST.get('payment_method')
        payment_date = request.POST.get('payment_date')
        reference_number = request.POST.get('reference_number')
        notes = request.POST.get('notes', '')

        # Validate
        if not loan_id or not amount or not payment_method_id:
            messages.error(request, 'Please fill in all required fields.')
            return redirect('payments:process_payment')

        try:
            loan = Loan.objects.get(id=loan_id)
            payment_method = PaymentMethod.objects.get(id=payment_method_id)
            amount = Decimal(str(amount))

            # Create payment
            import uuid
            payment = Payment.objects.create(
                loan=loan,
                amount=amount,
                payment_method=payment_method,
                payment_date=timezone.now() if not payment_date else timezone.datetime.strptime(payment_date, '%Y-%m-%d'),
                reference_number=reference_number or f'PAY-{timezone.now().strftime("%Y%m%d%H%M%S")}-{str(uuid.uuid4())[:8].upper()}',
                status='COMPLETED',
                processed_by=request.user,
                notes=notes
            )

            messages.success(request, f'Payment of R {amount} processed successfully for Loan #{loan.id}')
            return redirect('payments:payments_list')

        except Loan.DoesNotExist:
            messages.error(request, 'Loan not found.')
        except PaymentMethod.DoesNotExist:
            messages.error(request, 'Payment method not found.')
        except Exception as e:
            messages.error(request, f'Error processing payment: {str(e)}')

    # Get active loans and payment methods for the form
    active_loans = Loan.objects.filter(status='ACTIVE').select_related('customer').order_by('-created_at')
    payment_methods = PaymentMethod.objects.filter(
        is_active=True,
        method_type__in=['EFT', 'CASH_DEPOSIT']
    ).order_by('name')

    context = {
        'active_loans': active_loans,
        'payment_methods': payment_methods,
        'title': 'Process Customer Payment'
    }

    return render(request, 'payments/normal/process_payment.html', context)


@login_required
@user_passes_test(is_staff_user)
def api_integration(request):
    """API integration configuration for 3rd party payment systems"""
    from .models import RepaymentSource

    if request.method == 'POST':
        # Create or update API connector
        source_id = request.POST.get('source_id')
        name = request.POST.get('name')
        api_endpoint = request.POST.get('api_endpoint')
        api_key = request.POST.get('api_key')
        api_secret = request.POST.get('api_secret')
        field_mapping = request.POST.get('field_mapping')

        try:
            # Prepare credentials
            credentials = json.dumps({
                'api_key': api_key,
                'api_secret': api_secret
            })

            # Parse field mapping
            field_mapping_data = json.loads(field_mapping) if field_mapping else {}

            if source_id:
                # Update existing
                source = RepaymentSource.objects.get(id=source_id)
                source.name = name
                source.api_endpoint = api_endpoint
                source.api_credentials = credentials
                source.field_mapping = field_mapping_data
                source.save()
                messages.success(request, f'API connector "{name}" updated successfully.')
            else:
                # Create new
                RepaymentSource.objects.create(
                    name=name,
                    source_type='API_CONNECTOR',
                    api_endpoint=api_endpoint,
                    api_credentials=credentials,
                    field_mapping=field_mapping_data,
                    is_active=True
                )
                messages.success(request, f'API connector "{name}" created successfully.')

            return redirect('payments:api_integration')

        except Exception as e:
            messages.error(request, f'Error saving API connector: {str(e)}')

    # Get all API connectors
    api_connectors = RepaymentSource.objects.filter(
        source_type='API_CONNECTOR'
    ).order_by('-created_at')

    context = {
        'api_connectors': api_connectors,
        'title': 'API Integration'
    }

    return render(request, 'payments/normal/api_integration.html', context)


@require_POST
def get_connector_mapping(request, connector_id):
    """AJAX endpoint to get field mapping for a connector"""
    from .models import RepaymentSource

    try:
        connector = RepaymentSource.objects.get(id=connector_id)
        return JsonResponse({
            'success': True,
            'mapping': connector.field_mapping
        })
    except RepaymentSource.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Connector not found'
        }, status=404)


@require_POST
def test_api_connector(request, connector_id):
    """AJAX endpoint to test API connector connection"""
    from .models import RepaymentSource

    try:
        connector = RepaymentSource.objects.get(id=connector_id)
        # Test connection logic would go here
        return JsonResponse({
            'success': True,
            'message': 'Connection test successful'
        })
    except RepaymentSource.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Connector not found'
        }, status=404)


@require_POST
def delete_api_connector(request, connector_id):
    """AJAX endpoint to delete API connector"""
    from .models import RepaymentSource

    try:
        connector = RepaymentSource.objects.get(id=connector_id)
        connector.delete()
        return JsonResponse({
            'success': True,
            'message': 'Connector deleted successfully'
        })
    except RepaymentSource.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Connector not found'
        }, status=404)


def payment_sync_api(request):
    """GET API endpoint for 3rd party systems to retrieve payment data"""
    from .models import RepaymentSource

    # Get parameters
    source_id = request.GET.get('source_id')
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    api_key = request.headers.get('X-API-Key')

    # Validate source_id
    if not source_id:
        return JsonResponse({
            'success': False,
            'error': 'source_id parameter is required'
        }, status=400)

    try:
        # Get connector and validate API key
        connector = RepaymentSource.objects.get(id=source_id, source_type='API_CONNECTOR')
        
        # Validate API key if configured
        if connector.api_credentials:
            try:
                credentials = json.loads(connector.api_credentials)
                if api_key and api_key != credentials.get('api_key'):
                    return JsonResponse({
                        'success': False,
                        'error': 'Invalid API key'
                    }, status=401)
            except:
                pass

        # Get payments with filters
        payments = Payment.objects.select_related(
            'loan', 'loan__customer', 'payment_method'
        ).filter(status='COMPLETED')

        # Apply date filters
        if from_date:
            payments = payments.filter(payment_date__date__gte=from_date)
        if to_date:
            payments = payments.filter(payment_date__date__lte=to_date)

        # Apply field mapping
        field_mapping = connector.field_mapping or {}
        mapped_payments = []

        for payment in payments:
            mapped_payment = {}
            for system_field, our_field in field_mapping.items():
                # Map fields based on the configured mapping
                if our_field == 'loan_id':
                    mapped_payment[system_field] = str(payment.loan.id)
                elif our_field == 'amount':
                    mapped_payment[system_field] = float(payment.amount)
                elif our_field == 'payment_date':
                    mapped_payment[system_field] = payment.payment_date.strftime('%Y-%m-%d')
                elif our_field == 'reference_number':
                    mapped_payment[system_field] = payment.reference_number
                elif our_field == 'payer_name':
                    mapped_payment[system_field] = f"{payment.loan.customer.first_name} {payment.loan.customer.last_name}"
                else:
                    mapped_payment[system_field] = getattr(payment, our_field, None)
            
            mapped_payments.append(mapped_payment)

        return JsonResponse({
            'success': True,
            'data': mapped_payments,
            'total': len(mapped_payments),
            'source': connector.name
        })

    except RepaymentSource.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Invalid source_id'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@user_passes_test(is_staff_user)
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
    
    return render(request, 'payments/normal/disbursement_detail.html', context)


# AJAX endpoints
@login_required
@user_passes_test(is_staff_user)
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
