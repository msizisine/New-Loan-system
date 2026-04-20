from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum, Count, Avg, Q
from django.utils import timezone
from datetime import date, timedelta
from .models import (
    DashboardMetric, PortfolioSummary, RiskReport, PerformanceReport,
    UserActivity, SystemAlert
)
from .serializers import (
    DashboardMetricSerializer, PortfolioSummarySerializer, RiskReportSerializer,
    PerformanceReportSerializer, UserActivitySerializer, SystemAlertSerializer
)


class DashboardMetricViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DashboardMetric.objects.all()
    serializer_class = DashboardMetricSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['metric_type', 'date']
    ordering = ['-date', 'metric_type']
    
    @action(detail=False, methods=['get'])
    def current_metrics(self, request):
        """Get current dashboard metrics"""
        today = date.today()
        metrics = DashboardMetric.objects.filter(date=today)
        
        if not metrics.exists():
            # Generate today's metrics
            self.generate_daily_metrics(today)
            metrics = DashboardMetric.objects.filter(date=today)
        
        serializer = self.get_serializer(metrics, many=True)
        return Response(serializer.data)
    
    def generate_daily_metrics(self, target_date):
        """Generate daily dashboard metrics"""
        from apps.customers.models import Customer
        from apps.loans.models import Loan, LoanApplication
        from apps.payments.models import Payment
        
        # Total Customers
        DashboardMetric.objects.update_or_create(
            metric_type='TOTAL_CUSTOMERS',
            date=target_date,
            defaults={'value': Customer.objects.count()}
        )
        
        # Active Loans
        DashboardMetric.objects.update_or_create(
            metric_type='ACTIVE_LOANS',
            date=target_date,
            defaults={'value': Loan.objects.filter(status='ACTIVE').count()}
        )
        
        # Total Portfolio Value
        total_portfolio = Loan.objects.aggregate(
            total=Sum('balance_outstanding')
        )['total'] or 0
        DashboardMetric.objects.update_or_create(
            metric_type='TOTAL_PORTFOLIO',
            date=target_date,
            defaults={'value': total_portfolio}
        )
        
        # Monthly Disbursements
        month_start = target_date.replace(day=1)
        monthly_disbursements = Loan.objects.filter(
            disbursement_date__date__gte=month_start,
            disbursement_date__date__lte=target_date
        ).aggregate(total=Sum('amount_disbursed'))['total'] or 0
        DashboardMetric.objects.update_or_create(
            metric_type='MONTHLY_DISBURSEMENTS',
            date=target_date,
            defaults={'value': monthly_disbursements}
        )
        
        # Monthly Repayments
        monthly_repayments = Payment.objects.filter(
            payment_date__date__gte=month_start,
            payment_date__date__lte=target_date,
            status='COMPLETED'
        ).aggregate(total=Sum('amount'))['total'] or 0
        DashboardMetric.objects.update_or_create(
            metric_type='MONTHLY_REPAYMENTS',
            date=target_date,
            defaults={'value': monthly_repayments}
        )
        
        # Arrears Rate
        active_loans = Loan.objects.filter(status='ACTIVE').count()
        loans_in_arrears = Loan.objects.filter(status='ARREARS').count()
        arrears_rate = (loans_in_arrears / active_loans * 100) if active_loans > 0 else 0
        DashboardMetric.objects.update_or_create(
            metric_type='ARREARS_RATE',
            date=target_date,
            defaults={'value': arrears_rate}
        )
        
        # Approval Rate
        total_applications = LoanApplication.objects.filter(
            created_at__date__gte=month_start,
            created_at__date__lte=target_date
        ).count()
        approved_applications = LoanApplication.objects.filter(
            created_at__date__gte=month_start,
            created_at__date__lte=target_date,
            status='APPROVED'
        ).count()
        approval_rate = (approved_applications / total_applications * 100) if total_applications > 0 else 0
        DashboardMetric.objects.update_or_create(
            metric_type='APPROVAL_RATE',
            date=target_date,
            defaults={'value': approval_rate}
        )
        
        # Average Loan Size
        avg_loan_size = Loan.objects.aggregate(
            avg=Avg('principal_amount')
        )['avg'] or 0
        DashboardMetric.objects.update_or_create(
            metric_type='AVERAGE_LOAN_SIZE',
            date=target_date,
            defaults={'value': avg_loan_size}
        )


class PortfolioSummaryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PortfolioSummary.objects.all()
    serializer_class = PortfolioSummarySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['date']
    ordering = ['-date']
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        """Get latest portfolio summary"""
        latest = PortfolioSummary.objects.first()
        if not latest:
            # Generate today's summary
            today = date.today()
            summary = PortfolioSummary(date=today)
            summary.calculate_metrics()
            latest = summary
        
        serializer = self.get_serializer(latest)
        return Response(serializer.data)


class RiskReportViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = RiskReport.objects.all()
    serializer_class = RiskReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['report_date', 'overall_risk_level']
    ordering = ['-report_date']
    
    @action(detail=False, methods=['post'])
    def generate_risk_report(self, request):
        """Generate new risk report"""
        today = date.today()
        report = RiskReport(report_date=today)
        report.calculate_risk_scores()
        
        serializer = self.get_serializer(report)
        return Response(serializer.data)


class PerformanceReportViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PerformanceReport.objects.all()
    serializer_class = PerformanceReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['report_date', 'period_type']
    ordering = ['-report_date']


class UserActivityViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UserActivity.objects.all()
    serializer_class = UserActivitySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['user', 'module', 'action']
    search_fields = ['user__username', 'action']
    ordering = ['-timestamp']


class SystemAlertViewSet(viewsets.ModelViewSet):
    queryset = SystemAlert.objects.all()
    serializer_class = SystemAlertSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['alert_type', 'severity', 'is_active', 'acknowledged']
    search_fields = ['title', 'message']
    ordering = ['-created_at']
    
    @action(detail=True, methods=['post'])
    def acknowledge(self, request, pk=None):
        alert = self.get_object()
        alert.acknowledged = True
        alert.acknowledged_by = request.user
        alert.acknowledged_at = timezone.now()
        alert.save()
        
        return Response({
            'status': 'Alert acknowledged',
            'acknowledged_by': request.user.get_full_name(),
            'acknowledged_at': alert.acknowledged_at
        })
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        alert = self.get_object()
        alert.is_active = False
        alert.resolved_at = timezone.now()
        alert.save()
        
        return Response({
            'status': 'Alert resolved',
            'resolved_at': alert.resolved_at
        })
    
    @action(detail=False, methods=['get'])
    def active_alerts(self, request):
        """Get all active alerts"""
        alerts = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(alerts, many=True)
        return Response(serializer.data)
