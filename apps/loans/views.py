from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import LoanProduct, LoanApplication, Loan, LoanDocument
from .serializers import (
    LoanProductSerializer, LoanApplicationSerializer, LoanSerializer,
    LoanDocumentSerializer
)


class LoanProductViewSet(viewsets.ModelViewSet):
    queryset = LoanProduct.objects.all()
    serializer_class = LoanProductSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['interest_rate_type', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['name']


class LoanApplicationViewSet(viewsets.ModelViewSet):
    queryset = LoanApplication.objects.all()
    serializer_class = LoanApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['customer', 'loan_product', 'status']
    search_fields = ['customer__first_name', 'customer__last_name', 'purpose']
    ordering = ['-created_at']
    
    @action(detail=True, methods=['post'])
    def assess_application(self, request, pk=None):
        application = self.get_object()
        results = application.automated_assessment()
        return Response(results)
    
    @action(detail=True, methods=['post'])
    def approve_application(self, request, pk=None):
        application = self.get_object()
        application.status = 'APPROVED'
        application.reviewed_by = request.user
        application.review_date = timezone.now()
        application.save()
        
        return Response({
            'status': 'Application approved',
            'reviewed_by': request.user.get_full_name(),
            'review_date': application.review_date
        })
    
    @action(detail=True, methods=['post'])
    def reject_application(self, request, pk=None):
        application = self.get_object()
        reason = request.data.get('rejection_reason', '')
        application.status = 'REJECTED'
        application.rejection_reason = reason
        application.reviewed_by = request.user
        application.review_date = timezone.now()
        application.save()
        
        return Response({
            'status': 'Application rejected',
            'rejection_reason': reason,
            'reviewed_by': request.user.get_full_name()
        })


class LoanViewSet(viewsets.ModelViewSet):
    queryset = Loan.objects.all()
    serializer_class = LoanSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['customer', 'loan_product', 'status']
    search_fields = ['customer__first_name', 'customer__last_name', 'id']
    ordering = ['-created_at']
    
    @action(detail=True, methods=['post'])
    def disburse_loan(self, request, pk=None):
        loan = self.get_object()
        loan.status = 'ACTIVE'
        loan.disbursement_date = timezone.now()
        loan.disbursed_by = request.user
        loan.save()
        
        return Response({
            'status': 'Loan disbursed',
            'disbursement_date': loan.disbursement_date,
            'disbursed_by': request.user.get_full_name()
        })
    
    @action(detail=True, methods=['get'])
    def payment_schedule(self, request, pk=None):
        loan = self.get_object()
        from apps.payments.models import PaymentSchedule
        schedules = PaymentSchedule.objects.filter(loan=loan)
        
        schedule_data = []
        for schedule in schedules:
            schedule_data.append({
                'installment_number': schedule.installment_number,
                'due_date': schedule.due_date,
                'amount_due': schedule.amount_due,
                'principal_amount': schedule.principal_amount,
                'interest_amount': schedule.interest_amount,
                'service_fee': schedule.service_fee,
                'is_paid': schedule.is_paid,
                'paid_date': schedule.paid_date,
                'days_late': schedule.days_late,
                'late_fee': schedule.late_fee
            })
        
        return Response(schedule_data)
    
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        loan = self.get_object()
        loan.update_status()
        
        return Response({
            'status': loan.status,
            'balance_outstanding': loan.balance_outstanding,
            'days_in_arrears': loan.days_in_arrears
        })


class LoanDocumentViewSet(viewsets.ModelViewSet):
    queryset = LoanDocument.objects.all()
    serializer_class = LoanDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['loan', 'document_type']
    search_fields = ['loan__customer__first_name', 'loan__customer__last_name', 'description']
    ordering = ['-uploaded_at']
    
    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)
