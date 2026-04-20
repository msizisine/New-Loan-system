"""
URL patterns for charge management
"""

from django.urls import path
from . import views_charges

app_name = 'loans_staff_charges'

urlpatterns = [
    # Charge Dashboard
    path('', views_charges.charge_dashboard, name='charge_dashboard'),
    
    # Charge Processing
    path('process/', views_charges.process_charges, name='process_charges'),
    path('process-ajax/', views_charges.process_charges_ajax, name='process_charges_ajax'),
    
    # Charge Management
    path('list/', views_charges.charge_list, name='charge_list'),
    path('<int:charge_id>/', views_charges.charge_detail, name='charge_detail'),
    path('<int:charge_id>/waive/', views_charges.waive_charge, name='waive_charge'),
    
    # Batch Management
    path('batches/', views_charges.batch_list, name='batch_list'),
    path('batches/<int:batch_id>/', views_charges.batch_detail, name='batch_detail'),
    
    # Configuration
    path('add/', views_charges.charge_configuration_add, name='charge_configuration_add'),
    path('configuration/', views_charges.charge_configuration_list, name='charge_configuration_list'),
    path('configuration/add/', views_charges.charge_configuration_add, name='charge_configuration_add_alt'),
    path('configuration/<int:config_id>/edit/', views_charges.charge_configuration_edit, name='charge_configuration_edit'),
    path('configuration/<int:config_id>/delete/', views_charges.charge_configuration_delete, name='charge_configuration_delete'),
    
    # Bulk Processing
    path('process-all/', views_charges.process_all_monthly_charges, name='process_all_monthly_charges'),
    
    # Reports
    path('report/', views_charges.charge_report, name='charge_report'),
    path('export/', views_charges.export_charges_csv, name='export_charges_csv'),
]
