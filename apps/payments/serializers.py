from rest_framework import serializers
from .models import PaymentMethod, Disbursement, PaymentSchedule, Payment, Refund
from apps.loans.serializers import LoanSerializer


class PaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = [
            'id', 'name', 'method_type', 'description', 'is_active',
            'processing_fee_percentage', 'processing_fee_fixed'
        ]


class DisbursementSerializer(serializers.ModelSerializer):
    loan_details = LoanSerializer(source='loan', read_only=True)
    payment_method_name = serializers.CharField(source='payment_method.name', read_only=True)
    processed_by_name = serializers.CharField(source='processed_by.get_full_name', read_only=True)
    
    class Meta:
        model = Disbursement
        fields = [
            'id', 'loan', 'loan_details', 'amount', 'payment_method',
            'payment_method_name', 'bank_name', 'account_number',
            'account_holder', 'branch_code', 'status', 'reference_number',
            'transaction_id', 'processing_fee', 'net_amount',
            'requested_date', 'processed_date', 'completed_date',
            'processed_by', 'processed_by_name', 'notes', 'failure_reason'
        ]
        read_only_fields = [
            'reference_number', 'processing_fee', 'net_amount',
            'requested_date', 'processed_date', 'completed_date'
        ]


class PaymentScheduleSerializer(serializers.ModelSerializer):
    loan_customer = serializers.CharField(source='loan.customer.full_name', read_only=True)
    
    class Meta:
        model = PaymentSchedule
        fields = [
            'id', 'loan', 'loan_customer', 'installment_number', 'due_date',
            'amount_due', 'principal_amount', 'interest_amount',
            'service_fee', 'is_paid', 'paid_date', 'paid_amount',
            'days_late', 'late_fee', 'created_at'
        ]
        read_only_fields = ['created_at']


class PaymentSerializer(serializers.ModelSerializer):
    loan_details = LoanSerializer(source='loan', read_only=True)
    payment_method_name = serializers.CharField(source='payment_method.name', read_only=True)
    processed_by_name = serializers.CharField(source='processed_by.get_full_name', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'loan', 'loan_details', 'payment_schedule', 'amount',
            'payment_method', 'payment_method_name', 'status', 'reference_number',
            'transaction_id', 'processing_fee', 'net_amount',
            'payment_date', 'processed_date', 'payer_name', 'payer_reference',
            'processed_by', 'processed_by_name', 'notes', 'failure_reason'
        ]
        read_only_fields = [
            'reference_number', 'processing_fee', 'net_amount',
            'payment_date', 'processed_date'
        ]


class RefundSerializer(serializers.ModelSerializer):
    payment_details = PaymentSerializer(source='payment', read_only=True)
    refund_method_name = serializers.CharField(source='refund_method.name', read_only=True)
    requested_by_name = serializers.CharField(source='requested_by.get_full_name', read_only=True)
    processed_by_name = serializers.CharField(source='processed_by.get_full_name', read_only=True)
    
    class Meta:
        model = Refund
        fields = [
            'id', 'payment', 'payment_details', 'amount', 'reason',
            'status', 'reference_number', 'refund_method', 'refund_method_name',
            'bank_details', 'requested_date', 'processed_date',
            'requested_by', 'requested_by_name', 'processed_by',
            'processed_by_name'
        ]
        read_only_fields = [
            'reference_number', 'requested_date', 'processed_date',
            'requested_by'
        ]
