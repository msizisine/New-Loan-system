import django_filters
from .models import Customer


class CustomerFilter(django_filters.FilterSet):
    min_monthly_income = django_filters.NumberFilter(field_name="monthly_income", lookup_expr='gte')
    max_monthly_income = django_filters.NumberFilter(field_name="monthly_income", lookup_expr='lte')
    min_credit_score = django_filters.NumberFilter(field_name="credit_score", lookup_expr='gte')
    max_credit_score = django_filters.NumberFilter(field_name="credit_score", lookup_expr='lte')
    created_after = django_filters.DateFilter(field_name="created_at", lookup_expr='gte')
    created_before = django_filters.DateFilter(field_name="created_at", lookup_expr='lte')
    
    class Meta:
        model = Customer
        fields = {
            'gender': ['exact'],
            'employment_status': ['exact'],
            'province': ['exact'],
            'city': ['exact'],
            'fica_verified': ['exact'],
            'id_verified': ['exact'],
            'bank_account_verified': ['exact'],
            'is_active': ['exact'],
        }
