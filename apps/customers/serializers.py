from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Customer, FICADocument, CreditCheck, CustomerNote


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'password']
    
    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user


class CustomerSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    full_name = serializers.ReadOnlyField()
    age = serializers.ReadOnlyField()
    
    class Meta:
        model = Customer
        fields = [
            'id', 'user', 'first_name', 'last_name', 'full_name', 'south_african_id',
            'gender', 'date_of_birth', 'age', 'contact_number', 'email_address',
            'physical_address', 'postal_address', 'province', 'city', 'postal_code',
            'employment_status', 'employer_name', 'occupation', 'monthly_income',
            'employment_duration_months', 'bank_name', 'bank_account_number',
            'bank_account_type', 'bank_branch_code', 'credit_score',
            'credit_bureau_reference', 'fica_verified', 'fica_verification_date',
            'id_verified', 'id_verification_date', 'bank_account_verified',
            'bank_verification_date', 'created_at', 'updated_at', 'is_active'
        ]
        read_only_fields = [
            'fica_verification_date', 'id_verification_date', 
            'bank_verification_date', 'created_at', 'updated_at'
        ]


class CustomerCreateSerializer(serializers.ModelSerializer):
    user_data = UserSerializer(write_only=True)
    password = serializers.CharField(write_only=True)
    
    class Meta:
        model = Customer
        fields = [
            'user_data', 'password', 'first_name', 'last_name', 'south_african_id',
            'gender', 'date_of_birth', 'contact_number', 'email_address',
            'physical_address', 'postal_address', 'province', 'city', 'postal_code',
            'employment_status', 'employer_name', 'occupation', 'monthly_income',
            'employment_duration_months', 'bank_name', 'bank_account_number',
            'bank_account_type', 'bank_branch_code'
        ]
    
    def create(self, validated_data):
        user_data = validated_data.pop('user_data')
        password = validated_data.pop('password')
        
        # Create user account
        user = User.objects.create_user(
            username=user_data['username'],
            email=user_data.get('email', validated_data['email_address']),
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            password=password
        )
        
        # Create customer profile
        customer = Customer.objects.create(user=user, **validated_data)
        return customer


class FICADocumentSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    
    class Meta:
        model = FICADocument
        fields = [
            'id', 'customer', 'customer_name', 'document_type', 'document_file',
            'uploaded_at', 'verified', 'verified_at', 'verified_by', 'notes'
        ]
        read_only_fields = ['uploaded_at', 'verified_at', 'verified_by']


class CreditCheckSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    
    class Meta:
        model = CreditCheck
        fields = [
            'id', 'customer', 'customer_name', 'credit_bureau', 'check_date',
            'credit_score', 'total_debt', 'monthly_debt_repayments',
            'payment_history_score', 'adverse_records', 'check_reference'
        ]
        read_only_fields = ['check_date']


class CustomerNoteSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    
    class Meta:
        model = CustomerNote
        fields = [
            'id', 'customer', 'customer_name', 'created_by', 'created_by_name',
            'note', 'created_at', 'is_internal'
        ]
        read_only_fields = ['created_at', 'created_by']
