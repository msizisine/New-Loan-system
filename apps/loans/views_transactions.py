"""
Views for loan transaction management and statement generation
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from datetime import date, timedelta

from .models import Loan
from .services_transactions import TransactionService, PDFStatementService
from apps.customers.models import Customer


def is_staff_user(user):
    """Check if user is staff or admin"""
    return user.is_staff or user.is_superuser


@login_required
def loan_transactions(request, loan_id):
    """View all transactions for a specific loan"""
    loan = get_object_or_404(Loan.objects.select_related('customer'), id=loan_id)
    
    # Check if user is staff or the loan's customer
    if not (request.user.is_staff or request.user.is_superuser or loan.customer.user == request.user):
        return redirect('customers_frontend:customer_dashboard')
    
    # Get filter parameters
    transaction_type = request.GET.get('type', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Parse dates
    parsed_date_from = None
    parsed_date_to = None
    
    if date_from:
        try:
            parsed_date_from = date.fromisoformat(date_from)
        except ValueError:
            messages.error(request, 'Invalid date format for start date')
    
    if date_to:
        try:
            parsed_date_to = date.fromisoformat(date_to)
        except ValueError:
            messages.error(request, 'Invalid date format for end date')
    
    # Get transactions
    transaction_service = TransactionService()
    result = transaction_service.get_loan_transactions(
        loan_id=loan_id,
        transaction_type=transaction_type if transaction_type else None,
        date_from=parsed_date_from,
        date_to=parsed_date_to
    )
    
    if not result['success']:
        messages.error(request, f'Error loading transactions: {result["error"]}')
        return redirect('loans_staff:loan_detail', loan_id=loan_id)
    
    transactions = result['transactions']
    summary = result['summary']
    
    # Pagination
    paginator = Paginator(transactions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'loan': loan,
        'transactions': transactions,
        'summary': summary,
        'transaction_types': [
            ('', 'All Types'),
            ('DISBURSEMENT', 'Disbursements'),
            ('PAYMENT', 'Payments'),
            ('CHARGE', 'Charges')
        ],
        'current_type': transaction_type,
        'date_from': date_from,
        'date_to': date_to,
        'total_transactions': paginator.count
    }
    
    return render(request, 'loans/loan_transactions_fixed.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def generate_loan_statement(request, loan_id):
    """Generate PDF statement for a loan"""
    loan = get_object_or_404(Loan.objects.select_related('customer'), id=loan_id)
    
    # Get date range
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Parse dates
    parsed_date_from = None
    parsed_date_to = None
    
    if date_from:
        try:
            parsed_date_from = date.fromisoformat(date_from)
        except ValueError:
            messages.error(request, 'Invalid date format for start date')
            return redirect('loans_staff:loan_transactions', loan_id=loan_id)
    
    if date_to:
        try:
            parsed_date_to = date.fromisoformat(date_to)
        except ValueError:
            messages.error(request, 'Invalid date format for end date')
            return redirect('loans_staff:loan_transactions', loan_id=loan_id)
    
    try:
        pdf_service = PDFStatementService()
        result = pdf_service.generate_loan_statement_pdf(
            loan_id=loan_id,
            date_from=parsed_date_from,
            date_to=parsed_date_to
        )
        
        if result['success']:
            # Return PDF response
            response = HttpResponse(result['pdf_content'], content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{result["filename"]}"'
            return response
        else:
            messages.error(request, f'Error generating statement: {result["error"]}')
            
    except Exception as e:
        messages.error(request, f'Error generating statement: {str(e)}')
    
    return redirect('loans_staff:loan_transactions', loan_id=loan_id)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def customer_transactions(request, customer_id):
    """View all transactions for a customer across all loans"""
    customer = get_object_or_404(Customer, id=customer_id)
    
    # Get all loans for the customer
    loans = Loan.objects.filter(customer=customer)
    
    # Collect all transactions from all loans
    all_transactions = []
    transaction_service = TransactionService()
    
    for loan in loans:
        result = transaction_service.get_loan_transactions(loan_id=loan.id)
        if result['success']:
            for transaction in result['transactions']:
                transaction['loan_id'] = loan.id
                transaction['loan_number'] = f"LN{loan.id:06d}"
                all_transactions.append(transaction)
    
    # Sort by date
    all_transactions.sort(key=lambda x: x['date'], reverse=True)
    
    # Pagination
    paginator = Paginator(all_transactions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Calculate summary
    total_disbursed = sum(t['amount'] for t in all_transactions if t['type'] == 'DISBURSEMENT' and t['amount'] > 0)
    total_paid = sum(abs(t['amount']) for t in all_transactions if t['type'] == 'PAYMENT' and t['amount'] < 0)
    total_charges = sum(t['amount'] for t in all_transactions if t['type'] == 'CHARGE' and t['amount'] > 0)
    
    summary = {
        'total_transactions': len(all_transactions),
        'total_disbursed': total_disbursed,
        'total_paid': total_paid,
        'total_charges': total_charges,
        'current_balance': total_disbursed + total_charges - total_paid
    }
    
    context = {
        'customer': customer,
        'transactions': page_obj,
        'loans': loans,
        'summary': summary,
        'total_transactions': paginator.count
    }
    
    return render(request, 'loans/customer_transactions.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def transaction_summary(request):
    """Transaction summary dashboard"""
    transaction_service = TransactionService()
    
    # Get date range
    date_from = request.GET.get('date_from', (timezone.now() - timedelta(days=30)).date())
    date_to = request.GET.get('date_to', timezone.now().date())
    
    # Parse dates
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
    
    # Get summary statistics
    stats = {
        'total_loans': Loan.objects.count(),
        'active_loans': Loan.objects.filter(status='ACTIVE').count(),
        'total_disbursed': Loan.objects.aggregate(
            total=models.Sum('amount_disbursed')
        )['total'] or 0,
        'total_balance': Loan.objects.aggregate(
            total=models.Sum('balance_outstanding')
        )['total'] or 0,
        'date_from': date_from,
        'date_to': date_to
    }
    
    # Get recent transactions
    recent_transactions = []
    
    # Get recent disbursements
    recent_disbursements = LoanDisbursement.objects.filter(
        created_at__date__gte=date_from,
        created_at__date__lte=date_to
    ).select_related('loan', 'loan__customer').order_by('-created_at')[:10]
    
    for disbursement in recent_disbursements:
        recent_transactions.append({
            'type': 'DISBURSEMENT',
            'date': disbursement.created_at.date(),
            'description': f'Loan Disbursement - {disbursement.get_method_display()}',
            'reference': disbursement.transaction_reference or f'DIS{disbursement.id:06d}',
            'amount': disbursement.disbursement_amount,
            'customer_name': disbursement.loan.customer.full_name,
            'loan_number': f"LN{disbursement.loan.id:06d}"
        })
    
    # Get recent payments
    recent_payments = Payment.objects.filter(
        payment_date__gte=date_from,
        payment_date__lte=date_to
    ).select_related('loan', 'loan__customer', 'payment_method').order_by('-payment_date')[:10]
    
    for payment in recent_payments:
        recent_transactions.append({
            'type': 'PAYMENT',
            'date': payment.payment_date,
            'description': f'Payment - {payment.payment_method.name if payment.payment_method else "Unknown"}',
            'reference': payment.reference_number,
            'amount': -payment.amount,
            'customer_name': payment.loan.customer.full_name,
            'loan_number': f"LN{payment.loan.id:06d}"
        })
    
    # Sort by date
    recent_transactions.sort(key=lambda x: x['date'], reverse=True)
    
    context = {
        'stats': stats,
        'recent_transactions': recent_transactions[:10],
        'date_from': date_from,
        'date_to': date_to
    }
    
    return render(request, 'loans/transaction_summary.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
@require_POST
def export_transactions(request, loan_id=None, customer_id=None):
    """Export transactions to CSV"""
    from django.http import HttpResponse
    import csv
    from io import StringIO
    
    # Get date range
    date_from = request.POST.get('date_from', '')
    date_to = request.POST.get('date_to', '')
    
    # Parse dates
    parsed_date_from = None
    parsed_date_to = None
    
    if date_from:
        try:
            parsed_date_from = date.fromisoformat(date_from)
        except ValueError:
            messages.error(request, 'Invalid date format for start date')
            return redirect(request.META.get('HTTP_REFERER', '/'))
    
    if date_to:
        try:
            parsed_date_to = date.fromisoformat(date_to)
        except ValueError:
            messages.error(request, 'Invalid date format for end date')
            return redirect(request.META.get('HTTP_REFERER', '/'))
    
    # Create CSV file
    output = StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Date', 'Type', 'Description', 'Reference', 'Amount', 'Balance After',
        'Customer Name', 'Loan Number', 'Status'
    ])
    
    transaction_service = TransactionService()
    
    if loan_id:
        # Export single loan transactions
        result = transaction_service.get_loan_transactions(
            loan_id=loan_id,
            date_from=parsed_date_from,
            date_to=parsed_date_to
        )
        
        if result['success']:
            loan = result['loan']
            for transaction in result['transactions']:
                writer.writerow([
                    transaction['date'],
                    transaction['type'],
                    transaction['description'],
                    transaction['reference'],
                    transaction['amount'],
                    transaction['balance_after'],
                    loan.customer.full_name,
                    f"LN{loan.id:06d}",
                    transaction['status']
                ])
    
    elif customer_id:
        # Export customer transactions
        customer = get_object_or_404(Customer, id=customer_id)
        loans = Loan.objects.filter(customer=customer)
        
        for loan in loans:
            result = transaction_service.get_loan_transactions(
                loan_id=loan.id,
                date_from=parsed_date_from,
                date_to=parsed_date_to
            )
            
            if result['success']:
                for transaction in result['transactions']:
                    writer.writerow([
                        transaction['date'],
                        transaction['type'],
                        transaction['description'],
                        transaction['reference'],
                        transaction['amount'],
                        transaction['balance_after'],
                        customer.full_name,
                        f"LN{loan.id:06d}",
                        transaction['status']
                    ])
    
    # Create response
    response = HttpResponse(output.getvalue(), content_type='text/csv')
    
    if loan_id:
        filename = f"loan_transactions_{loan_id}_{timezone.now().strftime('%Y%m%d')}.csv"
    elif customer_id:
        filename = f"customer_transactions_{customer_id}_{timezone.now().strftime('%Y%m%d')}.csv"
    else:
        filename = f"transactions_{timezone.now().strftime('%Y%m%d')}.csv"
    
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response
