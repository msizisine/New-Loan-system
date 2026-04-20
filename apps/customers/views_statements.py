"""
Customer statement download views
"""

from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from datetime import date

from .models import Customer
from apps.loans.models import Loan
from apps.loans.services_transactions import PDFStatementService


@login_required
def download_customer_statement(request):
    """Download PDF statement for customer's active loan"""
    try:
        # Get customer from logged-in user
        customer = get_object_or_404(Customer, user=request.user)
        
        # Get customer's active loan
        loan = Loan.objects.filter(customer=customer, status='ACTIVE').first()
        if not loan:
            messages.error(request, 'You do not have an active loan to generate a statement for.')
            return redirect('customers_frontend:customer_dashboard')
        
        # Get date range from request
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
                return redirect('customers_frontend:customer_dashboard')
        
        if date_to:
            try:
                parsed_date_to = date.fromisoformat(date_to)
            except ValueError:
                messages.error(request, 'Invalid date format for end date')
                return redirect('customers_frontend:customer_dashboard')
        
        # Generate PDF statement
        pdf_service = PDFStatementService()
        result = pdf_service.generate_loan_statement_pdf(
            loan_id=loan.id,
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
    
    return redirect('customers_frontend:customer_dashboard')
