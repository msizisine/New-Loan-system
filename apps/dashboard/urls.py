from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    DashboardMetricViewSet, PortfolioSummaryViewSet, RiskReportViewSet,
    PerformanceReportViewSet, UserActivityViewSet, SystemAlertViewSet
)

router = DefaultRouter()
router.register(r'dashboard-metrics', DashboardMetricViewSet)
router.register(r'portfolio-summaries', PortfolioSummaryViewSet)
router.register(r'risk-reports', RiskReportViewSet)
router.register(r'performance-reports', PerformanceReportViewSet)
router.register(r'user-activities', UserActivityViewSet)
router.register(r'system-alerts', SystemAlertViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
