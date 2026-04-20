from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
import json

from .models import Loan, LoanDisbursement
from .forms_disbursement import DisbursementForm, DisbursementProcessForm, DisbursementProofForm, DisbursementSearchForm
from .notification_service import NotificationService
from .payment_services import OzowPaymentService, PaymentProviderError


@login_required
def disbursement_list(request):
    """List all disbursements with search and filtering"""
    form = DisbursementSearchForm(request.GET)
    disbursements = LoanDisbursement.objects.select_related('loan', 'loan__customer', 'processed_by').all()
    
    # Apply filters
    if form.is_valid():
        cleaned_data = form.cleaned_data
        
        # Search query
        search = cleaned_data.get('search')
        if search:
            disbursements = disbursements.filter(
                Q(loan_number__icontains=search) |
                Q(customer_name__icontains=search) |
                Q(transaction_reference__icontains=search)
            )
        
        # Status filter
        status = cleaned_data.get('status')
        if status:
            disbursements = disbursements.filter(status=status)
        
        # Method filter
        method = cleaned_data.get('method')
        if method:
            disbursements = disbursements.filter(method=method)
        
        # Date range filter
        date_from = cleaned_data.get('date_from')
        if date_from:
            disbursements = disbursements.filter(created_at__date__gte=date_from)
        
        date_to = cleaned_data.get('date_to')
        if date_to:
            disbursements = disbursements.filter(created_at__date__lte=date_to)
    
    # Pagination
    paginator = Paginator(disbursements, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'form': form,
        'disbursements': page_obj,
        'total_disbursements': disbursements.count(),
        'total_amount': sum(d.disbursement_amount for d in disbursements if d.status == 'COMPLETED'),
        'pending_count': disbursements.filter(status='PENDING').count(),
        'completed_count': disbursements.filter(status='COMPLETED').count(),
    }
    
    return render(request, 'loans/disbursement/disbursement_list.html', context)


@login_required
def create_disbursement(request, loan_id):
    """Create a new disbursement for a loan"""
    loan = get_object_or_404(Loan, id=loan_id)
    
    # Check if loan is eligible for disbursement
    if loan.status not in ['APPROVED', 'ACTIVE']:
        messages.error(request, 'This loan is not eligible for disbursement')
        return redirect('loans_staff:loan_detail', loan_id=loan.id)
    
    # Check remaining amount (principal + initiation fee)
    remaining_amount = loan.total_loan_amount - loan.amount_disbursed
    if remaining_amount <= 0:
        messages.error(request, 'This loan has been fully disbursed')
        return redirect('loans_staff:loan_detail', loan_id=loan.id)
    
    if request.method == 'POST':
        form = DisbursementForm(request.POST, loan=loan)
        if form.is_valid():
            disbursement = form.save(commit=False)
            disbursement.loan = loan
            disbursement.save()
            
            messages.success(request, f'Disbursement #{disbursement.id} created successfully')
            return redirect('loans_staff:disbursement_detail', disbursement_id=disbursement.id)
    else:
        form = DisbursementForm(loan=loan)
    
    context = {
        'form': form,
        'loan': loan,
        'remaining_amount': remaining_amount,
    }
    
    return render(request, 'loans/disbursement/disbursement_form.html', context)


@login_required
def disbursement_detail(request, disbursement_id):
    """View disbursement details"""
    disbursement = get_object_or_404(
        LoanDisbursement.objects.select_related('loan', 'loan__customer', 'processed_by'),
        id=disbursement_id
    )
    
    # Get related disbursements for the same loan
    related_disbursements = LoanDisbursement.objects.filter(
        loan=disbursement.loan
    ).exclude(id=disbursement.id).order_by('-created_at')
    
    context = {
        'disbursement': disbursement,
        'related_disbursements': related_disbursements,
        'can_process': disbursement.status == 'PENDING',
        'can_upload_proof': disbursement.status == 'COMPLETED',
    }
    
    return render(request, 'loans/disbursement/disbursement_detail.html', context)


@login_required
@require_POST
def process_disbursement(request, disbursement_id):
    """Process a disbursement"""
    disbursement = get_object_or_404(LoanDisbursement, id=disbursement_id)
    
    if disbursement.status != 'PENDING':
        messages.error(request, 'This disbursement cannot be processed')
        return redirect('loans_staff:disbursement_detail', disbursement_id=disbursement.id)
    
    form = DisbursementProcessForm(request.POST, instance=disbursement)
    if form.is_valid():
        # Process the disbursement
        success, message = disbursement.process_disbursement(user=request.user)
        
        if success:
            messages.success(request, message)
            
            # Send notification to customer
            try:
                notification_service = NotificationService(disbursement.loan)
                notification_service.send_disbursement_notification(disbursement)
            except Exception as e:
                messages.warning(request, f'Disbursement processed but notification failed: {str(e)}')
            
        else:
            messages.error(request, message)
    
    return redirect('loans_staff:disbursement_detail', disbursement_id=disbursement.id)


@login_required
@require_POST
def cancel_disbursement(request, disbursement_id):
    """Cancel a disbursement"""
    disbursement = get_object_or_404(LoanDisbursement, id=disbursement_id)
    
    if disbursement.status not in ['PENDING', 'PROCESSING']:
        messages.error(request, 'This disbursement cannot be cancelled')
        return redirect('loans_staff:disbursement_detail', disbursement_id=disbursement.id)
    
    disbursement.status = 'CANCELLED'
    disbursement.notes = f"Cancelled by {request.user.get_full_name()}. {disbursement.notes or ''}"
    disbursement.save()
    
    messages.success(request, 'Disbursement cancelled successfully')
    return redirect('loans_staff:disbursement_detail', disbursement_id=disbursement.id)


@login_required
def upload_disbursement_proof(request, disbursement_id):
    """Upload proof document for a disbursement"""
    disbursement = get_object_or_404(LoanDisbursement, id=disbursement_id)
    
    if disbursement.status != 'COMPLETED':
        messages.error(request, 'Proof can only be uploaded for completed disbursements')
        return redirect('loans_staff:disbursement_detail', disbursement_id=disbursement.id)
    
    if request.method == 'POST':
        form = DisbursementProofForm(request.POST, request.FILES, instance=disbursement)
        if form.is_valid():
            form.save()
            messages.success(request, 'Proof document uploaded successfully')
            return redirect('loans_staff:disbursement_detail', disbursement_id=disbursement.id)
    else:
        form = DisbursementProofForm(instance=disbursement)
    
    context = {
        'form': form,
        'disbursement': disbursement,
    }
    
    return render(request, 'loans/disbursement/disbursement_proof_form.html', context)


@login_required
def disbursement_dashboard(request):
    """Dashboard with disbursement statistics and recent activities"""
    # Statistics
    total_disbursements = LoanDisbursement.objects.count()
    pending_disbursements = LoanDisbursement.objects.filter(status='PENDING').count()
    processing_disbursements = LoanDisbursement.objects.filter(status='PROCESSING').count()
    completed_disbursements = LoanDisbursement.objects.filter(status='COMPLETED').count()
    failed_disbursements = LoanDisbursement.objects.filter(status='FAILED').count()
    
    # Total amounts
    total_amount = sum(d.disbursement_amount for d in LoanDisbursement.objects.filter(status='COMPLETED'))
    pending_amount = sum(d.disbursement_amount for d in LoanDisbursement.objects.filter(status='PENDING'))
    
    # Recent disbursements
    recent_disbursements = LoanDisbursement.objects.select_related(
        'loan', 'loan__customer', 'processed_by'
    ).order_by('-created_at')[:10]
    
    # Disbursements by method
    disbursements_by_method = {}
    for method, _ in LoanDisbursement.DISBURSEMENT_METHOD_CHOICES:
        count = LoanDisbursement.objects.filter(method=method, status='COMPLETED').count()
        amount = sum(d.disbursement_amount for d in LoanDisbursement.objects.filter(method=method, status='COMPLETED'))
        disbursements_by_method[method] = {
            'count': count,
            'amount': amount
        }
    
    context = {
        'total_disbursements': total_disbursements,
        'pending_disbursements': pending_disbursements,
        'processing_disbursements': processing_disbursements,
        'completed_disbursements': completed_disbursements,
        'failed_disbursements': failed_disbursements,
        'total_amount': total_amount,
        'pending_amount': pending_amount,
        'recent_disbursements': recent_disbursements,
        'disbursements_by_method': disbursements_by_method,
    }
    
    return render(request, 'loans/disbursement/disbursement_dashboard.html', context)


@login_required
def ajax_disbursement_stats(request):
    """AJAX endpoint for disbursement statistics"""
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Get date range from request
        days = int(request.GET.get('days', 30))
        start_date = timezone.now() - timezone.timedelta(days=days)
        
        # Disbursements in the period
        period_disbursements = LoanDisbursement.objects.filter(
            created_at__gte=start_date
        )
        
        stats = {
            'total': period_disbursements.count(),
            'pending': period_disbursements.filter(status='PENDING').count(),
            'processing': period_disbursements.filter(status='PROCESSING').count(),
            'completed': period_disbursements.filter(status='COMPLETED').count(),
            'failed': period_disbursements.filter(status='FAILED').count(),
            'amount': sum(d.disbursement_amount for d in period_disbursements.filter(status='COMPLETED')),
        }
        
        return JsonResponse(stats)
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def export_disbursements(request):
    """Export disbursements to CSV"""
    import csv
    from django.http import HttpResponse
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="disbursements.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'ID', 'Loan Number', 'Customer', 'Amount', 'Method', 'Status',
        'Transaction Reference', 'Created At', 'Processed At', 'Completed At'
    ])
    
    disbursements = LoanDisbursement.objects.select_related('loan', 'loan__customer').all()
    
    for disbursement in disbursements:
        writer.writerow([
            disbursement.id,
            disbursement.loan_number,
            disbursement.customer_name,
            disbursement.disbursement_amount,
            disbursement.get_method_display(),
            disbursement.get_status_display(),
            disbursement.transaction_reference,
            disbursement.created_at,
            disbursement.processed_at,
            disbursement.completed_at
        ])
    
    return response


@login_required
@require_POST
def ozow_webhook(request):
    """Handle Ozow payment webhooks"""
    try:
        # Get webhook data from POST
        webhook_data = json.loads(request.body)
        
        # Process webhook using Ozow service
        ozow_service = OzowPaymentService()
        result = ozow_service.process_webhook(webhook_data)
        
        # Send notification to customer if payment was successful
        if result.get('success') and result.get('status') == 'COMPLETED':
            try:
                disbursement = LoanDisbursement.objects.get(id=result.get('disbursement_id'))
                notification_service = NotificationService(disbursement.loan)
                notification_service.send_disbursement_notification(disbursement)
            except Exception as e:
                # Log error but don't fail the webhook response
                pass
        
        return JsonResponse({'status': 'success', 'message': 'Webhook processed successfully'})
        
    except PaymentProviderError as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': 'Internal server error'}, status=500)


@login_required
def check_payment_status(request, disbursement_id):
    """Check payment status for external payment providers"""
    disbursement = get_object_or_404(LoanDisbursement, id=disbursement_id)
    
    if not disbursement.payment_provider or not disbursement.payment_status_url:
        return JsonResponse({
            'status': 'error',
            'message': 'No external payment to check'
        })
    
    try:
        # For now, return current status - in real implementation, 
        # this would call the payment provider's API
        return JsonResponse({
            'status': 'success',
            'payment_status': disbursement.status,
            'provider': disbursement.payment_provider,
            'reference': disbursement.payment_reference,
            'webhook_received': disbursement.webhook_received
        })
        
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
