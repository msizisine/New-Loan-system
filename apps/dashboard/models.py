from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from decimal import Decimal
from datetime import date, timedelta
from apps.customers.models import Customer
from apps.loans.models import Loan, LoanApplication
from apps.payments.models import Payment


class DashboardMetric(models.Model):
    """Pre-calculated dashboard metrics for performance"""
    METRIC_TYPES = [
        ('TOTAL_CUSTOMERS', 'Total Customers'),
        ('ACTIVE_LOANS', 'Active Loans'),
        ('TOTAL_PORTFOLIO', 'Total Portfolio Value'),
        ('MONTHLY_DISBURSEMENTS', 'Monthly Disbursements'),
        ('MONTHLY_REPAYMENTS', 'Monthly Repayments'),
        ('ARREARS_RATE', 'Arrears Rate'),
        ('APPROVAL_RATE', 'Approval Rate'),
        ('AVERAGE_LOAN_SIZE', 'Average Loan Size'),
    ]
    
    metric_type = models.CharField(max_length=30, choices=METRIC_TYPES)
    value = models.DecimalField(max_digits=15, decimal_places=2)
    date = models.DateField()
    
    # Additional context
    change_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    comparison_period = models.CharField(max_length=20, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'dashboard_metrics'
        verbose_name = 'Dashboard Metric'
        verbose_name_plural = 'Dashboard Metrics'
        unique_together = ['metric_type', 'date']
        ordering = ['-date', 'metric_type']
    
    def __str__(self):
        return f"{self.get_metric_type_display()} - {self.date}: {self.value}"


class PortfolioSummary(models.Model):
    """Daily portfolio summary"""
    date = models.DateField(unique=True)
    
    # Customer metrics
    total_customers = models.PositiveIntegerField(default=0)
    new_customers = models.PositiveIntegerField(default=0)
    active_customers = models.PositiveIntegerField(default=0)
    
    # Loan metrics
    total_loans = models.PositiveIntegerField(default=0)
    active_loans = models.PositiveIntegerField(default=0)
    new_loans = models.PositiveIntegerField(default=0)
    completed_loans = models.PositiveIntegerField(default=0)
    
    # Financial metrics
    total_disbursed = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_outstanding = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_repaid = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Arrears metrics
    loans_in_arrears = models.PositiveIntegerField(default=0)
    arrears_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    arrears_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Application metrics
    applications_received = models.PositiveIntegerField(default=0)
    applications_approved = models.PositiveIntegerField(default=0)
    applications_rejected = models.PositiveIntegerField(default=0)
    approval_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'portfolio_summaries'
        verbose_name = 'Portfolio Summary'
        verbose_name_plural = 'Portfolio Summaries'
        ordering = ['-date']
    
    def __str__(self):
        return f"Portfolio Summary - {self.date}"
    
    def calculate_metrics(self):
        """Calculate daily portfolio metrics"""
        # Customer metrics
        self.total_customers = Customer.objects.count()
        self.new_customers = Customer.objects.filter(created_at__date=self.date).count()
        self.active_customers = Customer.objects.filter(
            loans__status='ACTIVE'
        ).distinct().count()
        
        # Loan metrics
        self.total_loans = Loan.objects.count()
        self.active_loans = Loan.objects.filter(status='ACTIVE').count()
        self.new_loans = Loan.objects.filter(created_at__date=self.date).count()
        self.completed_loans = Loan.objects.filter(status='COMPLETED').count()
        
        # Financial metrics
        self.total_disbursed = Loan.objects.aggregate(
            total=models.Sum('amount_disbursed')
        )['total'] or Decimal('0')
        
        self.total_outstanding = Loan.objects.aggregate(
            total=models.Sum('balance_outstanding')
        )['total'] or Decimal('0')
        
        self.total_repaid = Loan.objects.aggregate(
            total=models.Sum('total_paid')
        )['total'] or Decimal('0')
        
        # Arrears metrics
        self.loans_in_arrears = Loan.objects.filter(status='ARREARS').count()
        if self.active_loans > 0:
            self.arrears_percentage = (self.loans_in_arrears / self.active_loans) * 100
        
        self.arrears_amount = Loan.objects.filter(status='ARREARS').aggregate(
            total=models.Sum('balance_outstanding')
        )['total'] or Decimal('0')
        
        # Application metrics
        self.applications_received = LoanApplication.objects.filter(
            created_at__date=self.date
        ).count()
        
        self.applications_approved = LoanApplication.objects.filter(
            created_at__date=self.date, status='APPROVED'
        ).count()
        
        self.applications_rejected = LoanApplication.objects.filter(
            created_at__date=self.date, status='REJECTED'
        ).count()
        
        if self.applications_received > 0:
            self.approval_rate = (self.applications_approved / self.applications_received) * 100
        
        self.save()


class RiskReport(models.Model):
    """Risk assessment reports"""
    RISK_LEVELS = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    ]
    
    report_date = models.DateField()
    overall_risk_level = models.CharField(max_length=10, choices=RISK_LEVELS)
    
    # Risk metrics
    portfolio_concentration = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    credit_risk_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    liquidity_risk_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    operational_risk_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Risk indicators
    high_risk_loans = models.PositiveIntegerField(default=0)
    overdue_loans = models.PositiveIntegerField(default=0)
    default_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Recommendations
    risk_summary = models.TextField()
    recommendations = models.TextField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'risk_reports'
        verbose_name = 'Risk Report'
        verbose_name_plural = 'Risk Reports'
        ordering = ['-report_date']
    
    def __str__(self):
        return f"Risk Report - {self.report_date} ({self.overall_risk_level})"
    
    def calculate_risk_scores(self):
        """Calculate risk scores based on portfolio metrics"""
        # Credit risk based on arrears and defaults
        total_loans = Loan.objects.count()
        if total_loans > 0:
            overdue_loans = Loan.objects.filter(days_in_arrears__gt=30).count()
            self.credit_risk_score = (overdue_loans / total_loans) * 100
        
        # Liquidity risk based on cash flow
        monthly_disbursements = Loan.objects.filter(
            disbursement_date__month=self.report_date.month,
            disbursement_date__year=self.report_date.year
        ).aggregate(total=models.Sum('amount_disbursed'))['total'] or Decimal('0')
        
        monthly_repayments = Payment.objects.filter(
            payment_date__month=self.report_date.month,
            payment_date__year=self.report_date.year,
            status='COMPLETED'
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
        
        if monthly_disbursements > 0:
            self.liquidity_risk_score = max(0, 100 - (monthly_repayments / monthly_disbursements * 100))
        
        # Overall risk level
        avg_risk = (self.credit_risk_score + self.liquidity_risk_score) / 2
        if avg_risk < 20:
            self.overall_risk_level = 'LOW'
        elif avg_risk < 40:
            self.overall_risk_level = 'MEDIUM'
        elif avg_risk < 60:
            self.overall_risk_level = 'HIGH'
        else:
            self.overall_risk_level = 'CRITICAL'
        
        self.save()


class PerformanceReport(models.Model):
    """Performance analysis reports"""
    report_date = models.DateField()
    period_type = models.CharField(
        max_length=10,
        choices=[
            ('DAILY', 'Daily'),
            ('WEEKLY', 'Weekly'),
            ('MONTHLY', 'Monthly'),
            ('QUARTERLY', 'Quarterly'),
        ]
    )
    
    # Performance metrics
    loan_growth_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    customer_growth_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    profitability_margin = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    collection_efficiency = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Operational metrics
    average_processing_time = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    customer_satisfaction_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Financial performance
    interest_income = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    fee_income = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    operating_costs = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    net_profit = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Analysis
    performance_summary = models.TextField()
    key_insights = models.TextField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'performance_reports'
        verbose_name = 'Performance Report'
        verbose_name_plural = 'Performance Reports'
        ordering = ['-report_date']
    
    def __str__(self):
        return f"Performance Report - {self.report_date} ({self.get_period_type_display()})"


class UserActivity(models.Model):
    """Track user activity for analytics"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=100)
    module = models.CharField(max_length=50)
    
    # Performance metrics
    response_time = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    
    # Context
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'user_activities'
        verbose_name = 'User Activity'
        verbose_name_plural = 'User Activities'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['module', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.action} - {self.timestamp}"


class SystemAlert(models.Model):
    """System alerts and notifications"""
    ALERT_TYPES = [
        ('SYSTEM', 'System'),
        ('PERFORMANCE', 'Performance'),
        ('SECURITY', 'Security'),
        ('BUSINESS', 'Business'),
        ('COMPLIANCE', 'Compliance'),
    ]
    
    SEVERITY_LEVELS = [
        ('INFO', 'Info'),
        ('WARNING', 'Warning'),
        ('ERROR', 'Error'),
        ('CRITICAL', 'Critical'),
    ]
    
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
    severity = models.CharField(max_length=10, choices=SEVERITY_LEVELS)
    title = models.CharField(max_length=200)
    message = models.TextField()
    
    # Status
    is_active = models.BooleanField(default=True)
    acknowledged = models.BooleanField(default=False)
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    source = models.CharField(max_length=100, blank=True)
    reference_id = models.PositiveIntegerField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'system_alerts'
        verbose_name = 'System Alert'
        verbose_name_plural = 'System Alerts'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_severity_display()}: {self.title}"
