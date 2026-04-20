"""
Views for monthly charge management
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from datetime import date, timedelta
from decimal import Decimal
import json

from .models import Loan
from .models_charges import (
    MonthlyCharge, ChargeBatch, ChargeWaiver, ChargeConfiguration
)
from .services_charges import ChargeProcessingService, ChargeValidationService
from .forms_charges import ChargeProcessingForm, ChargeWaiverForm, ChargeConfigurationForm


def is_superuser(user):
    """Check if user is superuser"""
    return user.is_superuser


@login_required
@user_passes_test(is_superuser)
def charge_dashboard(request):
    """Dashboard for charge management"""
    # Get statistics
    total_charges = MonthlyCharge.objects.count()
    pending_charges = MonthlyCharge.objects.filter(status='PENDING').count()
    applied_charges = MonthlyCharge.objects.filter(status='APPLIED').count()
    
    # Get recent batches
    recent_batches = ChargeBatch.objects.all().order_by('-created_at')[:5]
    
    # Get today's charges
    today_charges = MonthlyCharge.objects.filter(charge_date=date.today()).count()
    
    # Get charge summary
    charge_service = ChargeProcessingService()
    summary = charge_service.get_charge_summary()
    
    # Get charge configurations from database
    charge_configs = ChargeConfiguration.objects.filter(
        Q(effective_to__gte=date.today()) | Q(effective_to__isnull=True),
        effective_from__lte=date.today()
    ).order_by('config_type')
    
    # Get NCR-compliant initiation fee configurations
    from .ncr_utils import NCRComplianceCalculator
    ncr_initiation_fees = NCRComplianceCalculator.MAX_INITIATION_FEES
    
    context = {
        'total_charges': total_charges,
        'pending_charges': pending_charges,
        'applied_charges': applied_charges,
        'today_charges': today_charges,
        'recent_batches': recent_batches,
        'charge_summary': summary,
        'charge_configs': charge_configs,
        'ncr_initiation_fees': ncr_initiation_fees,
    }
    
    return render(request, 'loans/charges/charge_dashboard.html', context)


@login_required
@user_passes_test(is_superuser)
def charge_configuration_list(request):
    """List all charge configurations"""
    configurations = ChargeConfiguration.objects.all().order_by('config_type')
    
    context = {
        'configurations': configurations,
        'title': 'Charge Configurations'
    }
    
    return render(request, 'loans/charges/configuration_list.html', context)


@login_required
@user_passes_test(is_superuser)
def charge_configuration_add(request):
    """Add a new charge configuration"""
    if request.method == 'POST':
        try:
            config = ChargeConfiguration.objects.create(
                config_type=request.POST.get('config_type'),
                value=Decimal(request.POST.get('value')),
                description=request.POST.get('description', ''),
                applies_to_new_loans=request.POST.get('applies_to_new_loans') == 'on',
                applies_to_existing_loans=request.POST.get('applies_to_existing_loans') == 'on',
                effective_from=date.fromisoformat(request.POST.get('effective_from')) if request.POST.get('effective_from') else date.today(),
                effective_to=date.fromisoformat(request.POST.get('effective_to')) if request.POST.get('effective_to') else None,
                created_by=request.user
            )
            messages.success(request, f'Charge configuration created successfully.')
            return redirect('loans_staff:charge_configuration_list')
        except Exception as e:
            messages.error(request, f'Error creating charge configuration: {str(e)}')
    
    context = {
        'config_types': ChargeConfiguration.CONFIG_TYPES,
        'title': 'Add Charge Configuration'
    }
    
    return render(request, 'loans/charges/configuration_form.html', context)


@login_required
@user_passes_test(is_superuser)
def charge_configuration_edit(request, config_id):
    """Edit an existing charge configuration"""
    config = get_object_or_404(ChargeConfiguration, id=config_id)
    
    if request.method == 'POST':
        try:
            config.config_type = request.POST.get('config_type')
            config.value = Decimal(request.POST.get('value'))
            config.description = request.POST.get('description', '')
            config.applies_to_new_loans = request.POST.get('applies_to_new_loans') == 'on'
            config.applies_to_existing_loans = request.POST.get('applies_to_existing_loans') == 'on'
            config.effective_from = date.fromisoformat(request.POST.get('effective_from')) if request.POST.get('effective_from') else date.today()
            config.effective_to = date.fromisoformat(request.POST.get('effective_to')) if request.POST.get('effective_to') else None
            config.save()
            messages.success(request, f'Charge configuration updated successfully.')
            return redirect('loans_staff:charge_configuration_list')
        except Exception as e:
            messages.error(request, f'Error updating charge configuration: {str(e)}')
    
    context = {
        'config': config,
        'config_types': ChargeConfiguration.CONFIG_TYPES,
        'title': 'Edit Charge Configuration'
    }
    
    return render(request, 'loans/charges/configuration_form.html', context)


@login_required
@user_passes_test(is_superuser)
def charge_configuration_delete(request, config_id):
    """Delete a charge configuration"""
    config = get_object_or_404(ChargeConfiguration, id=config_id)
    
    if request.method == 'POST':
        config.delete()
        messages.success(request, f'Charge configuration deleted successfully.')
        return redirect('loans_staff:charge_configuration_list')
    
    context = {
        'config': config,
        'title': 'Delete Charge Configuration'
    }
    
    return render(request, 'loans/charges/configuration_confirm_delete.html', context)


@login_required
@user_passes_test(is_superuser)
def process_all_monthly_charges(request):
    """Process monthly charges for all active loans"""
    if request.method == 'POST':
        try:
            from .services_charges import ChargeProcessingService
            from .models import Loan
            
            charge_date = date.today()
            charge_types = ['INTEREST', 'SERVICE_FEE', 'INSURANCE']
            
            # Check for active loans
            active_loans = Loan.objects.filter(status__in=['ACTIVE', 'ARREARS'])
            print(f"Active loans count: {active_loans.count()}")
            print(f"Active loans: {list(active_loans.values_list('id', 'status'))}")
            
            charge_service = ChargeProcessingService()
            results = charge_service.process_manual_charges(
                charge_date=charge_date,
                charge_types=charge_types,
                user=request.user,
                loan_ids=None  # Process all loans
            )
            
            print(f"Processing results: {results}")
            
            if results['total_loans'] == 0:
                messages.warning(request, 'No active loans found to process charges.')
            else:
                messages.success(request, f'Processed charges for {results["total_loans"]} loans. {results["applied_charges"]} charges applied.')
            
            return redirect('loans_staff:charge_dashboard')
        except Exception as e:
            print(f"Error processing monthly charges: {e}")
            import traceback
            traceback.print_exc()
            messages.error(request, f'Error processing monthly charges: {str(e)}')
            return redirect('loans_staff:charge_dashboard')
    
    # Show confirmation page
    from .models import Loan
    active_loans = Loan.objects.filter(status__in=['ACTIVE', 'ARREARS']).count()
    
    context = {
        'active_loans': active_loans,
        'title': 'Process All Monthly Charges'
    }
    
    return render(request, 'loans/charges/process_all_charges.html', context)


@login_required
@user_passes_test(is_superuser)
def process_charges(request):
    """Manual charge processing form"""
    if request.method == 'POST':
        form = ChargeProcessingForm(request.POST)
        if form.is_valid():
            try:
                charge_service = ChargeProcessingService()
                
                charge_date = form.cleaned_data['charge_date']
                charge_types = form.cleaned_data['charge_types']
                loan_ids = form.cleaned_data.get('loan_ids', '').strip()
                
                # Parse loan IDs if provided
                loan_id_list = []
                if loan_ids:
                    try:
                        loan_id_list = [int(id.strip()) for id in loan_ids.split(',') if id.strip()]
                    except ValueError:
                        messages.error(request, 'Invalid loan IDs format')
                        return render(request, 'loans/charges/process_charges.html', {'form': form})
                
                # Process charges
                results = charge_service.process_manual_charges(
                    charge_date=charge_date,
                    charge_types=charge_types,
                    user=request.user,
                    loan_ids=loan_id_list if loan_id_list else None
                )
                
                # Display results
                if results['applied_charges'] > 0:
                    messages.success(request, f"Successfully processed {results['applied_charges']} charges totaling R{results['applied_amount']:.2f}")
                
                if results['failed_charges'] > 0:
                    messages.error(request, f"Failed to process {results['failed_charges']} charges")
                
                if results['warnings']:
                    for warning in results['warnings'][:5]:  # Show first 5 warnings
                        messages.warning(request, warning)
                
                return redirect('loans_staff:charge_dashboard')
                
            except Exception as e:
                messages.error(request, f'Error processing charges: {str(e)}')
    else:
        form = ChargeProcessingForm(initial={'charge_date': date.today()})
    
    return render(request, 'loans/charges/process_charges.html', {'form': form})


@login_required
@user_passes_test(is_superuser)
@require_POST
def process_charges_ajax(request):
    """AJAX endpoint for processing charges"""
    try:
        data = json.loads(request.body)
        
        charge_date = date.fromisoformat(data.get('charge_date'))
        charge_types = data.get('charge_types', [])
        loan_ids = data.get('loan_ids', [])
        
        charge_service = ChargeProcessingService()
        results = charge_service.process_manual_charges(
            charge_date=charge_date,
            charge_types=charge_types,
            user=request.user,
            loan_ids=loan_ids if loan_ids else None
        )
        
        return JsonResponse({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


@login_required
@user_passes_test(is_superuser)
def charge_list(request):
    """List all charges with filtering"""
    charges = MonthlyCharge.objects.select_related('loan', 'loan__customer', 'applied_by')
    
    # Apply filters
    charge_type = request.GET.get('charge_type')
    status = request.GET.get('status')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    loan_id = request.GET.get('loan_id')
    
    if charge_type:
        charges = charges.filter(charge_type=charge_type)
    
    if status:
        charges = charges.filter(status=status)
    
    if date_from:
        charges = charges.filter(charge_date__gte=date_from)
    
    if date_to:
        charges = charges.filter(charge_date__lte=date_to)
    
    if loan_id:
        charges = charges.filter(loan_id=loan_id)
    
    # Pagination
    paginator = Paginator(charges, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'charges': page_obj,
        'total_charges': paginator.count,
        'filters': {
            'charge_type': charge_type,
            'status': status,
            'date_from': date_from,
            'date_to': date_to,
            'loan_id': loan_id,
        }
    }
    
    return render(request, 'loans/charges/charge_list.html', context)


@login_required
@user_passes_test(is_superuser)
def charge_detail(request, charge_id):
    """View charge details"""
    charge = get_object_or_404(
        MonthlyCharge.objects.select_related('loan', 'loan__customer', 'applied_by'),
        id=charge_id
    )
    
    context = {'charge': charge}
    return render(request, 'loans/charges/charge_detail.html', context)


@login_required
@user_passes_test(is_superuser)
@require_POST
def waive_charge(request, charge_id):
    """Waive a charge"""
    charge = get_object_or_404(MonthlyCharge, id=charge_id)
    
    if charge.status != 'PENDING':
        messages.error(request, 'Only pending charges can be waived')
        return redirect('loans_staff:charge_detail', charge_id=charge_id)
    
    reason = request.POST.get('reason', '')
    if not reason:
        messages.error(request, 'Reason is required for waiving a charge')
        return redirect('loans_staff:charge_detail', charge_id=charge_id)
    
    try:
        charge_service = ChargeProcessingService()
        success, message = charge_service.waive_charge(charge_id, reason, request.user)
        
        if success:
            messages.success(request, message)
        else:
            messages.error(request, message)
            
    except Exception as e:
        messages.error(request, f'Error waiving charge: {str(e)}')
    
    return redirect('loans_staff:charge_detail', charge_id=charge_id)


@login_required
@user_passes_test(is_superuser)
def batch_list(request):
    """List charge batches"""
    batches = ChargeBatch.objects.all().order_by('-created_at')
    
    # Pagination
    paginator = Paginator(batches, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {'batches': page_obj}
    return render(request, 'loans/charges/batch_list.html', context)


@login_required
@user_passes_test(is_superuser)
def batch_detail(request, batch_id):
    """View batch details"""
    batch = get_object_or_404(ChargeBatch, id=batch_id)
    
    # Get charges for this batch
    charges = MonthlyCharge.objects.filter(
        charge_date=batch.charge_date,
        charge_type__in=batch.charge_types_list
    ).select_related('loan', 'loan__customer')
    
    # Pagination
    paginator = Paginator(charges, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'batch': batch,
        'charges': page_obj,
        'has_charges': charges.exists(),
    }
    
    return render(request, 'loans/charges/batch_detail.html', context)


@login_required
@user_passes_test(is_superuser)
def configuration_list(request):
    """List charge configurations"""
    configs = ChargeConfiguration.objects.all().order_by('config_type')
    
    context = {'configs': configs}
    return render(request, 'loans/charges/configuration_list.html', context)


@login_required
@user_passes_test(is_superuser)
def create_configuration(request):
    """Create new charge configuration"""
    if request.method == 'POST':
        form = ChargeConfigurationForm(request.POST)
        if form.is_valid():
            config = form.save(commit=False)
            config.created_by = request.user
            config.save()
            
            messages.success(request, f'Configuration for {config.get_config_type_display()} created successfully!')
            return redirect('loans_staff:configuration_list')
    else:
        form = ChargeConfigurationForm()
    
    return render(request, 'loans/charges/configuration_form.html', {'form': form, 'title': 'Create Configuration'})


@login_required
@user_passes_test(is_superuser)
def edit_configuration(request, config_id):
    """Edit charge configuration"""
    config = get_object_or_404(ChargeConfiguration, id=config_id)
    
    if request.method == 'POST':
        form = ChargeConfigurationForm(request.POST, instance=config)
        if form.is_valid():
            form.save()
            messages.success(request, f'Configuration updated successfully!')
            return redirect('loans_staff:configuration_list')
    else:
        form = ChargeConfigurationForm(instance=config)
    
    return render(request, 'loans/charges/configuration_form.html', {'form': form, 'title': 'Edit Configuration'})


@login_required
@user_passes_test(is_superuser)
def charge_report(request):
    """Generate charge reports"""
    # Get date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    charge_type = request.GET.get('charge_type')
    
    charges = MonthlyCharge.objects.select_related('loan', 'loan__customer')
    
    if date_from:
        charges = charges.filter(charge_date__gte=date_from)
    
    if date_to:
        charges = charges.filter(charge_date__lte=date_to)
    
    if charge_type:
        charges = charges.filter(charge_type=charge_type)
    
    # Calculate totals
    total_charges = charges.count()
    total_amount = charges.aggregate(total=Sum('charge_amount'))['total'] or 0
    
    # Group by charge type
    by_type = charges.values('charge_type').annotate(
        count=models.Count('id'),
        amount=models.Sum('charge_amount')
    ).order_by('charge_type')
    
    # Group by status
    by_status = charges.values('status').annotate(
        count=models.Count('id'),
        amount=models.Sum('charge_amount')
    ).order_by('status')
    
    context = {
        'charges': charges.order_by('-charge_date')[:100],  # Last 100 charges
        'total_charges': total_charges,
        'total_amount': total_amount,
        'by_type': by_type,
        'by_status': by_status,
        'filters': {
            'date_from': date_from,
            'date_to': date_to,
            'charge_type': charge_type,
        }
    }
    
    return render(request, 'loans/charges/charge_report.html', context)


@login_required
@user_passes_test(is_superuser)
def export_charges_csv(request):
    """Export charges to CSV"""
    charges = MonthlyCharge.objects.select_related('loan', 'loan__customer', 'applied_by')
    
    # Apply filters
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    charge_type = request.GET.get('charge_type')
    
    if date_from:
        charges = charges.filter(charge_date__gte=date_from)
    
    if date_to:
        charges = charges.filter(charge_date__lte=date_to)
    
    if charge_type:
        charges = charges.filter(charge_type=charge_type)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="charges.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Reference Number', 'Loan ID', 'Customer', 'Charge Type', 'Amount',
        'Charge Date', 'Period Start', 'Period End', 'Status', 'Applied Date', 'Applied By'
    ])
    
    for charge in charges:
        writer.writerow([
            charge.reference_number,
            charge.loan.id,
            charge.loan.customer.full_name,
            charge.get_charge_type_display(),
            str(charge.charge_amount),
            charge.charge_date,
            charge.period_start,
            charge.period_end,
            charge.get_status_display(),
            charge.applied_date,
            charge.applied_by.get_full_name() if charge.applied_by else ''
        ])
    
    return response
