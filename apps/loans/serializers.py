from rest_framework import serializers
from .models import LoanProduct, LoanApplication, Loan, LoanDocument
from apps.customers.serializers import CustomerSerializer


class LoanProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanProduct
        fields = [
            'id', 'name', 'description', 'minimum_amount', 'maximum_amount',
            'minimum_term_months', 'maximum_term_months', 'interest_rate_type',
            'interest_rate', 'initiation_fee', 'service_fee',
            'minimum_credit_score', 'minimum_income', 'fica_required',
            'employment_required', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class LoanApplicationSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    loan_product_name = serializers.CharField(source='loan_product.name', read_only=True)
    customer_details = CustomerSerializer(source='customer', read_only=True)
    
    class Meta:
        model = LoanApplication
        fields = [
            'id', 'customer', 'customer_name', 'customer_details',
            'loan_product', 'loan_product_name', 'requested_amount',
            'requested_term_months', 'purpose', 'credit_score_check',
            'affordability_check', 'fica_check', 'employment_check',
            'status', 'approved_amount', 'approved_term_months',
            'approved_interest_rate', 'reviewed_by', 'review_date',
            'rejection_reason', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'credit_score_check', 'affordability_check', 'fica_check',
            'employment_check', 'reviewed_by', 'review_date',
            'created_at', 'updated_at'
        ]


class LoanSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    loan_product_name = serializers.CharField(source='loan_product.name', read_only=True)
    customer_details = CustomerSerializer(source='customer', read_only=True)
    
    class Meta:
        model = Loan
        fields = [
            'id', 'loan_application', 'customer', 'customer_name',
            'customer_details', 'loan_product', 'loan_product_name',
            'principal_amount', 'interest_rate', 'term_months',
            'monthly_payment', 'total_repayment', 'initiation_fee',
            'monthly_service_fee', 'status', 'application_date',
            'approval_date', 'disbursement_date', 'first_payment_date',
            'maturity_date', 'amount_disbursed', 'total_paid',
            'balance_outstanding', 'days_in_arrears', 'last_payment_date',
            'approved_by', 'disbursed_by', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'monthly_payment', 'total_repayment', 'initiation_fee',
            'monthly_service_fee', 'balance_outstanding', 'days_in_arrears',
            'created_at', 'updated_at'
        ]


class LoanDocumentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source='uploaded_by.get_full_name', read_only=True)
    loan_customer = serializers.CharField(source='loan.customer.full_name', read_only=True)
    
    class Meta:
        model = LoanDocument
        fields = [
            'id', 'loan', 'loan_customer', 'document_type', 'document_file',
            'description', 'uploaded_at', 'uploaded_by', 'uploaded_by_name'
        ]
        read_only_fields = ['uploaded_at', 'uploaded_by']
