from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PaymentMethodViewSet, DisbursementViewSet, PaymentScheduleViewSet,
    PaymentViewSet, RefundViewSet
)
from . import views_admin, views_normal, views_repayment

router = DefaultRouter()
router.register(r'payment-methods', PaymentMethodViewSet)
router.register(r'disbursements', DisbursementViewSet)
router.register(r'payment-schedules', PaymentScheduleViewSet)
router.register(r'refunds', RefundViewSet)

app_name = 'payments'

urlpatterns = [
    # API endpoints
    path('', include(router.urls)),
    
    # Admin payment management (superuser only)
    path('admin/', include([
        path('', views_admin.payments_dashboard, name='admin_dashboard'),
        path('payment-methods/', views_admin.payment_methods_list, name='admin_payment_methods'),
        path('payments/', views_admin.payments_list, name='admin_payments_list'),
        path('payments/<int:payment_id>/', views_admin.payment_detail, name='admin_payment_detail'),
        path('disbursements/', views_admin.disbursements_list, name='admin_disbursements_list'),
        path('disbursements/<int:disbursement_id>/', views_admin.disbursement_detail, name='admin_disbursement_detail'),
        path('refunds/', views_admin.refunds_list, name='admin_refunds_list'),
        path('schedules/', views_admin.payment_schedules_list, name='admin_schedules_list'),
        path('repayment-sources/', views_admin.repayment_sources_list, name='admin_repayment_sources'),
        path('repayment-batches/', views_admin.repayment_batches_list, name='admin_repayment_batches'),
        path('api-logs/', views_admin.api_connector_logs, name='admin_api_logs'),
        path('ajax/stats/', views_admin.ajax_payment_stats, name='admin_ajax_stats'),
    ])),
    
    # Normal payment management (staff level)
    path('', include([
        path('', views_normal.payments_dashboard, name='dashboard'),
        path('payment-methods/', views_normal.payment_methods_list, name='payment_methods'),
        path('payments/', views_normal.payments_list, name='payments_list'),
        path('payments/<int:payment_id>/', views_normal.payment_detail, name='payment_detail'),
        path('process/', views_normal.process_payment, name='process_payment'),
        path('csv-upload/', views_repayment.csv_upload, name='csv_upload'),
        path('csv-upload/template/', views_repayment.download_csv_template, name='download_csv_template'),
        path('api-integration/', views_normal.api_integration, name='api_integration'),
        path('connector/<int:connector_id>/mapping/', views_normal.get_connector_mapping, name='get_connector_mapping'),
        path('connector/<int:connector_id>/test/', views_normal.test_api_connector, name='test_api_connector'),
        path('connector/<int:connector_id>/delete/', views_normal.delete_api_connector, name='delete_api_connector'),
        path('sync/', views_normal.payment_sync_api, name='payment_sync_api'),
        path('disbursements/', views_normal.disbursements_list, name='disbursements_list'),
        path('disbursements/<int:disbursement_id>/', views_normal.disbursement_detail, name='disbursement_detail'),
        path('refunds/', views_normal.refunds_list, name='refunds_list'),
        path('schedules/', views_normal.payment_schedules_list, name='schedules_list'),
        path('ajax/stats/', views_normal.ajax_payment_stats, name='ajax_stats'),
    ])),
]
