from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import PaymentMethod, Disbursement, PaymentSchedule, Payment, Refund
from .serializers import (
    PaymentMethodSerializer, DisbursementSerializer, PaymentScheduleSerializer,
    PaymentSerializer, RefundSerializer
)


class PaymentMethodViewSet(viewsets.ModelViewSet):
    queryset = PaymentMethod.objects.all()
    serializer_class = PaymentMethodSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['method_type', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['name']


class DisbursementViewSet(viewsets.ModelViewSet):
    queryset = Disbursement.objects.all()
    serializer_class = DisbursementSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['loan', 'payment_method', 'status']
    search_fields = ['reference_number', 'loan__customer__first_name', 'loan__customer__last_name']
    ordering = ['-requested_date']
    
    @action(detail=True, methods=['post'])
    def process_disbursement(self, request, pk=None):
        disbursement = self.get_object()
        disbursement.status = 'PROCESSING'
        disbursement.save()
        
        return Response({
            'status': 'Disbursement marked as processing'
        })
    
    @action(detail=True, methods=['post'])
    def complete_disbursement(self, request, pk=None):
        disbursement = self.get_object()
        disbursement.complete_disbursement()
        
        return Response({
            'status': 'Disbursement completed',
            'completed_date': disbursement.completed_date
        })


class PaymentScheduleViewSet(viewsets.ModelViewSet):
    queryset = PaymentSchedule.objects.all()
    serializer_class = PaymentScheduleSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['loan', 'is_paid']
    search_fields = ['loan__customer__first_name', 'loan__customer__last_name']
    ordering = ['loan', 'installment_number']
    
    @action(detail=True, methods=['post'])
    def update_late_fees(self, request, pk=None):
        schedule = self.get_object()
        schedule.update_status()
        
        return Response({
            'days_late': schedule.days_late,
            'late_fee': schedule.late_fee
        })


class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['loan', 'payment_method', 'status']
    search_fields = ['reference_number', 'loan__customer__first_name', 'loan__customer__last_name']
    ordering = ['-payment_date']
    
    @action(detail=True, methods=['post'])
    def process_payment(self, request, pk=None):
        payment = self.get_object()
        payment.status = 'PROCESSING'
        payment.save()
        
        return Response({
            'status': 'Payment marked as processing'
        })
    
    @action(detail=True, methods=['post'])
    def complete_payment(self, request, pk=None):
        payment = self.get_object()
        payment.status = 'COMPLETED'
        payment.processed_date = timezone.now()
        payment.processed_by = request.user
        payment.save()
        
        return Response({
            'status': 'Payment completed',
            'processed_date': payment.processed_date
        })
    
    @action(detail=True, methods=['post'])
    def apply_payment(self, request, pk=None):
        payment = self.get_object()
        if payment.status == 'COMPLETED':
            payment.apply_payment()
            
            return Response({
                'status': 'Payment applied to loan',
                'loan_balance': payment.loan.balance_outstanding
            })
        else:
            return Response({
                'error': 'Payment must be completed before applying'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def create_payment(self, request):
        """
        Create a new payment via GET request
        Required query parameters:
        - loan_id: ID of the loan
        - amount: Payment amount
        - payment_method_id: ID of the payment method
        - reference_number: Payment reference number (optional)
        """
        from apps.loans.models import Loan
        from decimal import Decimal, InvalidOperation
        
        # Get required parameters from query string
        loan_id = request.query_params.get('loan_id')
        amount = request.query_params.get('amount')
        payment_method_id = request.query_params.get('payment_method_id')
        reference_number = request.query_params.get('reference_number', '')
        notes = request.query_params.get('notes', '')
        
        # Validate required parameters
        if not loan_id:
            return Response({
                'error': 'loan_id parameter is required',
                'example': '/api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=1'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not amount:
            return Response({
                'error': 'amount parameter is required',
                'example': '/api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=1'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not payment_method_id:
            return Response({
                'error': 'payment_method_id parameter is required',
                'example': '/api/payments/create_payment/?loan_id=1&amount=1000&payment_method_id=1'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Validate and convert parameters
            loan_id = int(loan_id)
            amount = Decimal(amount)
            payment_method_id = int(payment_method_id)
            
            # Validate amount is positive
            if amount <= 0:
                return Response({
                    'error': 'Amount must be greater than 0'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get loan and validate
            try:
                loan = Loan.objects.get(id=loan_id)
            except Loan.DoesNotExist:
                return Response({
                    'error': f'Loan with ID {loan_id} not found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Validate loan status
            if loan.status not in ['ACTIVE', 'ARREARS']:
                return Response({
                    'error': f'Loan must be ACTIVE or ARREARS to create payment. Current status: {loan.status}'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get payment method and validate
            try:
                payment_method = PaymentMethod.objects.get(id=payment_method_id, is_active=True)
            except PaymentMethod.DoesNotExist:
                return Response({
                    'error': f'Payment method with ID {payment_method_id} not found or inactive'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Generate reference number if not provided
            if not reference_number:
                from django.utils import timezone
                timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
                reference_number = f'PAY{timestamp}{loan.id:04d}'
            
            # Create payment
            payment = Payment.objects.create(
                loan=loan,
                amount=amount,
                payment_method=payment_method,
                reference_number=reference_number,
                payment_date=timezone.now().date(),
                status='PENDING',
                notes=notes
            )
            
            # Serialize and return the created payment
            serializer = self.get_serializer(payment)
            
            return Response({
                'success': True,
                'message': 'Payment created successfully',
                'payment': serializer.data
            }, status=status.HTTP_201_CREATED)
            
        except ValueError as e:
            return Response({
                'error': f'Invalid parameter format: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except InvalidOperation:
            return Response({
                'error': 'Invalid amount format. Use decimal format (e.g., 1000.50)'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'error': f'Error creating payment: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RefundViewSet(viewsets.ModelViewSet):
    queryset = Refund.objects.all()
    serializer_class = RefundSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['payment', 'status']
    search_fields = ['reference_number', 'payment__reference_number']
    ordering = ['-requested_date']
    
    def perform_create(self, serializer):
        serializer.save(requested_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def process_refund(self, request, pk=None):
        refund = self.get_object()
        refund.status = 'PROCESSING'
        refund.save()
        
        return Response({
            'status': 'Refund marked as processing'
        })
    
    @action(detail=True, methods=['post'])
    def complete_refund(self, request, pk=None):
        refund = self.get_object()
        refund.status = 'COMPLETED'
        refund.processed_date = timezone.now()
        refund.processed_by = request.user
        refund.save()
        
        return Response({
            'status': 'Refund completed',
            'processed_date': refund.processed_date
        })
