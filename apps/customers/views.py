from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from .models import Customer, FICADocument, CreditCheck, CustomerNote
from .serializers import (
    CustomerSerializer, FICADocumentSerializer, CreditCheckSerializer,
    CustomerNoteSerializer, CustomerCreateSerializer
)
from .filters import CustomerFilter


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_class = CustomerFilter
    search_fields = ['first_name', 'last_name', 'south_african_id', 'email_address']
    ordering_fields = ['created_at', 'first_name', 'last_name', 'monthly_income']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return CustomerCreateSerializer
        return CustomerSerializer
    
    @action(detail=True, methods=['post'])
    def verify_fica(self, request, pk=None):
        customer = self.get_object()
        customer.fica_verified = True
        customer.fica_verification_date = timezone.now()
        customer.save()
        
        return Response({
            'status': 'FICA verification completed',
            'verified_at': customer.fica_verification_date
        })
    
    @action(detail=True, methods=['post'])
    def verify_id(self, request, pk=None):
        customer = self.get_object()
        customer.id_verified = True
        customer.id_verification_date = timezone.now()
        customer.save()
        
        return Response({
            'status': 'ID verification completed',
            'verified_at': customer.id_verification_date
        })
    
    @action(detail=True, methods=['post'])
    def verify_bank_account(self, request, pk=None):
        customer = self.get_object()
        customer.bank_account_verified = True
        customer.bank_verification_date = timezone.now()
        customer.save()
        
        return Response({
            'status': 'Bank account verification completed',
            'verified_at': customer.bank_verification_date
        })
    
    @action(detail=True, methods=['get'])
    def affordability_score(self, request, pk=None):
        customer = self.get_object()
        score = customer.calculate_affordability_score()
        return Response({'affordability_score': score})
    
    @action(detail=True, methods=['get'])
    def credit_history(self, request, pk=None):
        customer = self.get_object()
        credit_checks = CreditCheck.objects.filter(customer=customer)
        serializer = CreditCheckSerializer(credit_checks, many=True)
        return Response(serializer.data)


class FICADocumentViewSet(viewsets.ModelViewSet):
    queryset = FICADocument.objects.all()
    serializer_class = FICADocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['customer', 'document_type', 'verified']
    ordering = ['-uploaded_at']
    
    def perform_create(self, serializer):
        serializer.save()
    
    @action(detail=True, methods=['post'])
    def verify_document(self, request, pk=None):
        document = self.get_object()
        document.verified = True
        document.verified_at = timezone.now()
        document.verified_by = request.user
        document.save()
        
        return Response({
            'status': 'Document verified',
            'verified_at': document.verified_at
        })


class CreditCheckViewSet(viewsets.ModelViewSet):
    queryset = CreditCheck.objects.all()
    serializer_class = CreditCheckSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['customer', 'credit_bureau']
    ordering = ['-check_date']
    
    def perform_create(self, serializer):
        serializer.save()


class CustomerNoteViewSet(viewsets.ModelViewSet):
    queryset = CustomerNote.objects.all()
    serializer_class = CustomerNoteSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['customer', 'is_internal', 'created_by']
    ordering = ['-created_at']
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
