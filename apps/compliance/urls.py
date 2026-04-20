from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    NCRRegistrationViewSet, ComplianceReportViewSet, AuditLogViewSet,
    RegulatoryAlertViewSet, DocumentRetentionViewSet, ComplianceCheckViewSet,
    FICReportViewSet
)
from . import views_normal

router = DefaultRouter()
router.register(r'ncr-registrations', NCRRegistrationViewSet)
router.register(r'compliance-reports', ComplianceReportViewSet)
router.register(r'audit-logs', AuditLogViewSet)
router.register(r'regulatory-alerts', RegulatoryAlertViewSet)
router.register(r'document-retention', DocumentRetentionViewSet)
router.register(r'compliance-checks', ComplianceCheckViewSet)
router.register(r'fic-reports', FICReportViewSet)

app_name = 'compliance_normal'

urlpatterns = [
    # API endpoints
    path('compliance/', include(router.urls)),

    # Normal compliance management
    path('compliance/admin/', include([
        path('', views_normal.compliance_dashboard, name='dashboard'),
        path('reports/', views_normal.compliance_reports_list, name='reports_list'),
        path('reports/create/', views_normal.compliance_report_create, name='report_create'),
        path('reports/<int:report_id>/', views_normal.compliance_report_detail, name='report_detail'),
        path('reports/<int:report_id>/edit/', views_normal.compliance_report_edit, name='report_edit'),
        path('reports/<int:report_id>/generate/', views_normal.generate_compliance_report_data, name='report_generate'),
        path('reports/<int:report_id>/view/', views_normal.compliance_report_view, name='report_view'),
        path('reports/<int:report_id>/download_pdf/', views_normal.compliance_report_download_pdf, name='report_download_pdf'),
        path('reports/<int:report_id>/download_csv/', views_normal.compliance_report_download_csv, name='report_download_csv'),
        path('fic-reports/', views_normal.fic_reports_list, name='fic_reports_list'),
        path('alerts/', views_normal.regulatory_alerts_list, name='alerts_list'),
        path('alerts/<int:alert_id>/resolve/', views_normal.resolve_alert, name='resolve_alert'),
        path('audit-logs/', views_normal.audit_logs_list, name='audit_logs'),
        path('checks/', views_normal.compliance_checks_list, name='checks_list'),
        path('checks/<int:check_id>/run/', views_normal.run_compliance_check, name='run_check'),
        path('document-retention/', views_normal.document_retention_list, name='document_retention'),
        path('ncr-registrations/', views_normal.ncr_registrations_list, name='ncr_registrations'),
        path('ajax/stats/', views_normal.ajax_compliance_stats, name='ajax_stats'),
    ])),
]
