from django.contrib import admin
from django.utils.html import format_html
from .models import Customer, FICADocument, CreditCheck, CustomerNote


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = [
        'full_name', 'south_african_id', 'contact_number', 'email_address',
        'employment_status', 'monthly_income', 'fica_status', 'created_at'
    ]
    list_filter = [
        'gender', 'employment_status', 'fica_verified', 'id_verified',
        'bank_account_verified', 'province', 'created_at'
    ]
    search_fields = [
        'first_name', 'last_name', 'south_african_id', 'email_address',
        'contact_number'
    ]
    readonly_fields = [
        'created_at', 'updated_at', 'age', 'affordability_score'
    ]
    fieldsets = (
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'south_african_id', 'gender', 
                      'date_of_birth', 'age', 'contact_number', 'email_address')
        }),
        ('Address Information', {
            'fields': ('physical_address', 'postal_address', 'province', 'city', 'postal_code')
        }),
        ('Employment Information', {
            'fields': ('employment_status', 'employer_name', 'occupation', 
                      'monthly_income', 'employment_duration_months')
        }),
        ('Bank Information', {
            'fields': ('bank_name', 'bank_account_number', 'bank_account_type', 'bank_branch_code')
        }),
        ('Credit Information', {
            'fields': ('credit_score', 'credit_bureau_reference')
        }),
        ('Verification Status', {
            'fields': ('fica_verified', 'fica_verification_date', 'id_verified', 
                      'id_verification_date', 'bank_account_verified', 'bank_verification_date')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at', 'is_active', 'affordability_score'),
            'classes': ('collapse',)
        }),
    )
    
    def fica_status(self, obj):
        if obj.fica_verified:
            return format_html('<span style="color: green;">✓ FICA Verified</span>')
        else:
            return format_html('<span style="color: red;">✗ Not Verified</span>')
    fica_status.short_description = 'FICA Status'
    
    def affordability_score(self, obj):
        score = obj.calculate_affordability_score()
        color = 'green' if score >= 70 else 'orange' if score >= 40 else 'red'
        return format_html(f'<span style="color: {color};">{score}/100</span>')
    affordability_score.short_description = 'Affordability Score'


@admin.register(FICADocument)
class FICADocumentAdmin(admin.ModelAdmin):
    list_display = [
        'customer', 'document_type', 'uploaded_at', 'verified', 'verified_at'
    ]
    list_filter = [
        'document_type', 'verified', 'uploaded_at'
    ]
    search_fields = [
        'customer__first_name', 'customer__last_name', 'customer__south_african_id'
    ]
    readonly_fields = ['uploaded_at']
    
    actions = ['mark_as_verified', 'mark_as_unverified']
    
    def mark_as_verified(self, request, queryset):
        queryset.update(verified=True)
        self.message_user(request, f'{queryset.count()} documents marked as verified.')
    mark_as_verified.short_description = 'Mark selected documents as verified'
    
    def mark_as_unverified(self, request, queryset):
        queryset.update(verified=False)
        self.message_user(request, f'{queryset.count()} documents marked as unverified.')
    mark_as_unverified.short_description = 'Mark selected documents as unverified'


@admin.register(CreditCheck)
class CreditCheckAdmin(admin.ModelAdmin):
    list_display = [
        'customer', 'credit_bureau', 'credit_score', 'total_debt', 
        'monthly_debt_repayments', 'payment_history_score', 'check_date'
    ]
    list_filter = [
        'credit_bureau', 'check_date'
    ]
    search_fields = [
        'customer__first_name', 'customer__last_name', 'credit_bureau'
    ]
    readonly_fields = ['check_date']
    
    fieldsets = (
        ('Check Information', {
            'fields': ('customer', 'credit_bureau', 'check_date', 'check_reference')
        }),
        ('Credit Scores', {
            'fields': ('credit_score', 'payment_history_score')
        }),
        ('Debt Information', {
            'fields': ('total_debt', 'monthly_debt_repayments', 'adverse_records')
        }),
    )


@admin.register(CustomerNote)
class CustomerNoteAdmin(admin.ModelAdmin):
    list_display = [
        'customer', 'created_by', 'created_at', 'is_internal', 'note_preview'
    ]
    list_filter = [
        'is_internal', 'created_at'
    ]
    search_fields = [
        'customer__first_name', 'customer__last_name', 'note'
    ]
    readonly_fields = ['created_at']
    
    def note_preview(self, obj):
        return obj.note[:100] + '...' if len(obj.note) > 100 else obj.note
    note_preview.short_description = 'Note Preview'
