"""
Views for repayment capture functionality
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db.models import Q
import csv
import json
import io
from datetime import datetime

from .models import Payment, PaymentMethod, RepaymentSource, RepaymentBatch, RepaymentImport, APIConnectorLog
from .forms_repayment import ManualRepaymentForm, CSVUploadForm, RepaymentSourceForm, RepaymentSearchForm
from apps.loans.models import Loan
from .services import RepaymentService


@login_required
def repayment_dashboard(request):
    """Main dashboard for repayment management"""
    # Get statistics
    total_repayments = Payment.objects.count()
    today_repayments = Payment.objects.filter(
        payment_date__date=timezone.now().date()
    ).count()
    
    # Recent repayments
    recent_repayments = Payment.objects.select_related(
        'loan', 'loan__customer', 'payment_method'
    ).order_by('-payment_date')[:10]
    
    # Active sources
    active_sources = RepaymentSource.objects.filter(is_active=True)
    
    context = {
        'total_repayments': total_repayments,
        'today_repayments': today_repayments,
        'recent_repayments': recent_repayments,
        'active_sources': active_sources,
    }
    
    return render(request, 'payments/repayment_dashboard.html', context)


@login_required
def manual_repayment(request):
    """Manual repayment entry form"""
    if request.method == 'POST':
        form = ManualRepaymentForm(request.POST, user=request.user)
        if form.is_valid():
            try:
                repayment_service = RepaymentService()
                payment = repayment_service.process_manual_repayment(
                    form.cleaned_data, 
                    request.user
                )
                
                messages.success(request, f'Repayment {payment.reference_number} processed successfully!')
                return redirect('payments:repayment_detail', payment_id=payment.id)
                
            except Exception as e:
                messages.error(request, f'Error processing repayment: {str(e)}')
    else:
        form = ManualRepaymentForm(user=request.user)
    
    return render(request, 'payments/manual_repayment.html', {'form': form})


@login_required
def csv_upload(request):
    """Handle CSV upload for bulk repayments"""
    if request.method == 'POST':
        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            repayment_service = RepaymentService()
            batch = repayment_service.process_csv_upload(
                form.cleaned_data['csv_file'],
                form.cleaned_data['source'],
                request.user
            )
            messages.success(request, f'CSV upload processed! Batch {batch.batch_reference} created.')
            return redirect('payments:batch_detail', batch_id=batch.id)
        else:
            messages.error(request, 'Error processing CSV')
    else:
        form = CSVUploadForm()
    
    return render(request, 'payments/csv_upload.html', {'form': form})


@login_required
def download_csv_template(request):
    """Download CSV template for bulk payment upload"""
    import csv
    from django.http import HttpResponse

    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="payment_upload_template.csv"'

    writer = csv.writer(response)
    # Write header
    writer.writerow(['loan_id', 'amount', 'payment_date', 'reference', 'payment_method'])
    # Write example row
    writer.writerow(['1', '5000.00', '2026-04-18', 'REF-001', 'EFT'])

    return response


@login_required
def batch_detail(request, batch_id):
    """View details of a repayment batch"""
    batch = get_object_or_404(RepaymentBatch, id=batch_id)
    imports = RepaymentImport.objects.filter(batch=batch).select_related('loan', 'payment')
    
    # Pagination for imports
    paginator = Paginator(imports, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'batch': batch,
        'imports': page_obj,
        'has_imports': imports.exists(),
    }
    
    return render(request, 'payments/batch_detail.html', context)


@login_required
def api_sources(request):
    """Manage API connector sources"""
    sources = RepaymentSource.objects.all().order_by('name')
    
    return render(request, 'payments/api_sources.html', {'sources': sources})


@login_required
def create_api_source(request):
    """Create new API connector source"""
    if request.method == 'POST':
        form = RepaymentSourceForm(request.POST)
        if form.is_valid():
            source = form.save(commit=False)
            
            # Encrypt API credentials if provided
            if source.source_type == 'API_CONNECTOR':
                credentials = json.loads(source.api_credentials)
                source.set_credentials(credentials)
            
            source.save()
            
            messages.success(request, f'API source {source.name} created successfully!')
            return redirect('payments:api_sources')
    else:
        form = RepaymentSourceForm()
    
    return render(request, 'payments/create_api_source.html', {'form': form})


@login_required
def edit_api_source(request, source_id):
    """Edit API connector source"""
    source = get_object_or_404(RepaymentSource, id=source_id)
    
    if request.method == 'POST':
        form = RepaymentSourceForm(request.POST, instance=source)
        if form.is_valid():
            source = form.save(commit=False)
            
            # Re-encrypt API credentials if changed
            if source.source_type == 'API_CONNECTOR':
                credentials = json.loads(source.api_credentials)
                source.set_credentials(credentials)
            
            source.save()
            
            messages.success(request, f'API source {source.name} updated successfully!')
            return redirect('payments:api_sources')
    else:
        form = RepaymentSourceForm(instance=source)
        
        # Decrypt credentials for display (mask sensitive data)
        if source.source_type == 'API_CONNECTOR' and source.api_credentials:
            credentials = source.get_credentials()
            # Mask sensitive fields for display
            masked_credentials = {}
            for key, value in credentials.items():
                if 'key' in key.lower() or 'secret' in key.lower() or 'password' in key.lower():
                    masked_credentials[key] = '*' * len(str(value))
                else:
                    masked_credentials[key] = value
            form.initial['api_credentials'] = json.dumps(masked_credentials)
    
    return render(request, 'payments/edit_api_source.html', {'form': form, 'source': source})


@login_required
@require_POST
def test_api_connection(request, source_id):
    """Test API connector connection"""
    source = get_object_or_404(RepaymentSource, id=source_id)
    
    try:
        repayment_service = RepaymentService()
        result = repayment_service.test_api_connection(source)
        
        # Log the test
        APIConnectorLog.objects.create(
            source=source,
            action_type='TEST',
            request_data={'test': True},
            response_data=result,
            success=result.get('success', False),
            status_code=result.get('status_code'),
            error_message=result.get('error', '')
        )
        
        if result.get('success'):
            messages.success(request, f'Connection to {source.name} successful!')
        else:
            messages.error(request, f'Connection failed: {result.get("error", "Unknown error")}')
            
    except Exception as e:
        messages.error(request, f'Connection test failed: {str(e)}')
    
    return redirect('payments:edit_api_source', source_id=source_id)


@login_required
@require_POST
def sync_api_repayments(request, source_id):
    """Manually trigger API sync"""
    source = get_object_or_404(RepaymentSource, id=source_id)
    
    try:
        repayment_service = RepaymentService()
        batch = repayment_service.sync_api_repayments(source, request.user)
        
        if batch:
            messages.success(request, f'Sync completed! Batch {batch.batch_reference} created.')
            return redirect('payments:batch_detail', batch_id=batch.id)
        else:
            messages.info(request, 'No new repayments found.')
            
    except Exception as e:
        messages.error(request, f'Sync failed: {str(e)}')
    
    return redirect('payments:api_sources')


@login_required
def repayment_list(request):
    """List all repayments with search and filtering"""
    form = RepaymentSearchForm(request.GET)
    repayments = Payment.objects.select_related('loan', 'loan__customer', 'payment_method')
    
    # Apply filters
    if form.is_valid():
        cleaned_data = form.cleaned_data
        
        # Search query
        search = cleaned_data.get('search')
        if search:
            repayments = repayments.filter(
                Q(reference_number__icontains=search) |
                Q(loan__customer__full_name__icontains=search) |
                Q(loan__id__icontains=search) |
                Q(payer_name__icontains=search)
            )
        
        # Source type filter
        source_type = cleaned_data.get('source_type')
        if source_type:
            # This would need to be implemented based on how you track sources
            pass
        
        # Status filter
        status = cleaned_data.get('status')
        if status:
            repayments = repayments.filter(status=status)
        
        # Date range filter
        date_from = cleaned_data.get('date_from')
        if date_from:
            repayments = repayments.filter(payment_date__date__gte=date_from)
        
        date_to = cleaned_data.get('date_to')
        if date_to:
            repayments = repayments.filter(payment_date__date__lte=date_to)
        
        # Amount range filter
        amount_min = cleaned_data.get('amount_min')
        if amount_min:
            repayments = repayments.filter(amount__gte=amount_min)
        
        amount_max = cleaned_data.get('amount_max')
        if amount_max:
            repayments = repayments.filter(amount__lte=amount_max)
    
    # Pagination
    paginator = Paginator(repayments, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'form': form,
        'repayments': page_obj,
        'total_repayments': paginator.count,
    }
    
    return render(request, 'payments/repayment_list.html', context)


@login_required
def repayment_detail(request, payment_id):
    """View individual repayment details"""
    payment = get_object_or_404(
        Payment.objects.select_related('loan', 'loan__customer', 'payment_method', 'processed_by'),
        id=payment_id
    )
    
    context = {'payment': payment}
    return render(request, 'payments/repayment_detail.html', context)


@login_required
def export_repayments_csv(request):
    """Export repayments to CSV"""
    repayments = Payment.objects.select_related('loan', 'loan__customer', 'payment_method')
    
    # Apply filters from search form
    form = RepaymentSearchForm(request.GET)
    if form.is_valid():
        # Apply same filtering logic as repayment_list
        pass  # Implement filtering logic here
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="repayments.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Reference Number', 'Loan ID', 'Customer', 'Amount', 'Payment Method',
        'Payment Date', 'Status', 'Transaction ID', 'Payer Name'
    ])
    
    for payment in repayments:
        writer.writerow([
            payment.reference_number,
            payment.loan.id,
            payment.loan.customer.full_name,
            str(payment.amount),
            payment.payment_method.name,
            payment.payment_date.strftime('%Y-%m-%d %H:%M:%S'),
            payment.get_status_display(),
            payment.transaction_id or '',
            payment.payer_name or ''
        ])
    
    return response
