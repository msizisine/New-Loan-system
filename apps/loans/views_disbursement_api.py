"""
API views for loan disbursement
"""

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.contrib.auth.decorators import login_required
import json

from .models import Loan, LoanDisbursement
from .notification_service import NotificationService


@csrf_exempt
@require_POST
@login_required
def disburse_loan_api(request, loan_id):
    """API endpoint to disburse a loan"""
    try:
        # Get the loan
        loan = Loan.objects.get(id=loan_id)
        
        # Check if loan is eligible for disbursement
        if loan.status != 'PENDING_DISBURSEMENT':
            return JsonResponse({
                'success': False,
                'message': 'Loan is not eligible for disbursement'
            }, status=400)
        
        # Create disbursement record
        disbursement = LoanDisbursement.objects.create(
            loan=loan,
            disbursement_amount=loan.principal_amount,
            method='EFT',  # Default method
            processed_by=request.user,
            status='COMPLETED',
            transaction_reference=f'DISB{loan.id}{timezone.now().strftime("%Y%m%d%H%M%S")}',
            processed_at=timezone.now(),
            completed_at=timezone.now()
        )
        
        # Update loan status
        loan.status = 'ACTIVE'
        loan.amount_disbursed = loan.principal_amount
        loan.disbursement_date = timezone.now()
        loan.first_payment_date = timezone.now().date() + timezone.timedelta(days=30)
        loan.maturity_date = loan.first_payment_date + timezone.timedelta(days=30 * loan.term_months)
        loan.disbursed_by = request.user
        loan.save()
        
        # Send notification to customer
        try:
            notification_service = NotificationService(loan.loan_application)
            notification_service.send_disbursement_notification(disbursement)
            print(f"[DISBURSEMENT] Notifications sent for loan {loan.id}")
        except Exception as e:
            print(f"[DISBURSEMENT] Failed to send notifications: {str(e)}")
        
        print(f"[DISBURSEMENT] Loan {loan.id} disbursed successfully")
        
        return JsonResponse({
            'success': True,
            'message': f'Loan {loan.id} disbursed successfully',
            'loan_id': loan.id,
            'disbursement_id': disbursement.id,
            'status': loan.status
        })
        
    except Loan.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Loan not found'
        }, status=404)
    except Exception as e:
        print(f"[DISBURSEMENT] Error: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'Error disbursing loan: {str(e)}'
        }, status=500)
