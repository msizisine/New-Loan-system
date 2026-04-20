"""
URL patterns for superuser admin panel
"""

from django.urls import path, include
from . import views, views_normal

app_name = 'admin_panel'

urlpatterns = [
    # Original admin views (superuser only)
    path('', views.dashboard, name='dashboard'),
    
    # Staff Management
    path('staff/', views.staff_management, name='staff_management'),
    path('staff/list/', views.staff_list, name='staff_list'),
    path('staff/<int:user_id>/edit/', views.edit_staff_user, name='edit_staff_user'),
    path('staff/<int:user_id>/toggle/', views.toggle_staff_user, name='toggle_staff_user'),
    
    # Rate and Charge Management
    path('rates/', views.rate_management, name='rate_management'),
    path('rates/update/', views.update_interest_rate, name='update_interest_rate'),
    path('charges/', views.charge_management, name='charge_management'),
    path('charges/<int:config_id>/update/', views.update_charge_config, name='update_charge_config'),
    path('charges/create/', views.update_charge_config, name='create_charge_config'),
    
    # Loan Products
    path('products/', views.loan_products, name='loan_products'),
    path('products/create/', views.create_loan_product, name='create_loan_product'),
    path('products/<int:product_id>/edit/', views.edit_loan_product, name='edit_loan_product'),
    
    # System Settings
    path('settings/', views.system_settings, name='system_settings'),
    
    # Analytics and Reporting
    path('analytics/', views.analytics, name='analytics'),
    
    # Bulk Operations
    path('bulk/', views.bulk_operations, name='bulk_operations'),
    
    # API and System
    path('api/', views.api_settings, name='api_settings'),
    path('logs/', views.system_logs, name='system_logs'),
    
    # Compliance Reports
    path('compliance/', views.compliance_reports, name='compliance_reports'),
    path('compliance/<int:report_id>/', views.compliance_report_detail, name='compliance_report_detail'),
    path('compliance/create/', views.create_compliance_report, name='create_compliance_report'),
    path('compliance/analytics/', views.compliance_analytics, name='compliance_analytics'),
    path('compliance/violations/', views.compliance_violations, name='compliance_violations'),
    path('compliance/export/', views.export_compliance_report, name='export_compliance_report'),
    path('compliance/check/', views.run_compliance_check, name='run_compliance_check'),
    
    # AJAX Endpoints
    path('ajax/statistics/', views.ajax_get_statistics, name='ajax_statistics'),
    path('ajax/user-stats/', views.ajax_get_user_stats, name='ajax_user_stats'),
    
    # Normal system config views (superuser only)
    path('normal/', include([
        path('', views_normal.system_config_dashboard, name='normal_dashboard'),
        path('products/', views_normal.loan_products_config, name='normal_loan_products'),
        path('charges/', views_normal.charge_configuration, name='normal_charge_configuration'),
        path('charges/add/', views_normal.charge_configuration_add, name='normal_charge_configuration_add'),
        path('charges/<int:config_id>/edit/', views_normal.charge_configuration_edit, name='normal_charge_configuration_edit'),
        path('charges/<int:config_id>/delete/', views_normal.charge_configuration_delete, name='normal_charge_configuration_delete'),
        path('charges/<int:config_id>/toggle/', views_normal.charge_configuration_toggle, name='normal_charge_configuration_toggle'),
        path('settings/', views_normal.system_settings_normal, name='normal_system_settings'),
        path('users/', views_normal.user_management_normal, name='normal_user_management'),
        path('users/<int:user_id>/edit/', views_normal.edit_user_normal, name='normal_edit_user'),
        path('users/<int:user_id>/reset-password/', views_normal.reset_user_password, name='normal_reset_password'),
        path('api/', views_normal.api_configuration, name='normal_api_configuration'),
        path('logs/', views_normal.system_logs_normal, name='normal_system_logs'),
        path('backup/', views_normal.backup_configuration, name='normal_backup_configuration'),
        path('ajax/stats/', views_normal.ajax_system_stats, name='normal_ajax_stats'),
        path('ajax/toggle/', views_normal.toggle_system_setting, name='normal_toggle_setting'),
    ])),
]
