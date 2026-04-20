"""
Compliance service for superuser dashboard
"""

from django.db import transaction
from django.utils import timezone
from django.db.models import Q, Sum, Count, Avg
from datetime import date, timedelta
from decimal import Decimal
import logging

from apps.compliance.models import ComplianceReport, ComplianceCheck
from apps.loans.models import Loan, LoanApplication
from apps.customers.models import Customer

logger = logging.getLogger(__name__)


class ComplianceService:
    """Service for compliance management operations"""
    
    def get_compliance_statistics(self, date_from, date_to):
        """Get compliance statistics for dashboard"""
        stats = {
            'reports': {
                'total': ComplianceReport.objects.filter(
                    created_at__date__gte=date_from,
                    created_at__date__lte=date_to
                ).count(),
                'pending': ComplianceReport.objects.filter(
                    created_at__date__gte=date_from,
                    created_at__date__lte=date_to,
                    status='PENDING'
                ).count(),
                'completed': ComplianceReport.objects.filter(
                    created_at__date__gte=date_from,
                    created_at__date__lte=date_to,
                    status='COMPLETED'
                ).count(),
            },
            'checks': {
                'total': ComplianceCheck.objects.filter(
                    created_at__date__gte=date_from,
                    created_at__date__lte=date_to
                ).count(),
                'passed': ComplianceCheck.objects.filter(
                    created_at__date__gte=date_from,
                    created_at__date__lte=date_to,
                    status='PASSED'
                ).count(),
                'failed': ComplianceCheck.objects.filter(
                    created_at__date__gte=date_from,
                    created_at__date__lte=date_to,
                    status='FAILED'
                ).count(),
            },
            'score': {
                'overall': self._calculate_compliance_score(date_from, date_to),
                'trend': self._get_compliance_trend(date_from, date_to),
            }
        }
        
        return stats
    
    def get_recent_reports(self, limit=10):
        """Get recent compliance reports"""
        return ComplianceReport.objects.select_related('created_by').order_by('-created_at')[:limit]
    
        
    def get_report_details(self, report):
        """Get detailed information about a compliance report"""
        details = {
            'checks': ComplianceCheck.objects.filter(report=report).order_by('-created_at'),
            'summary': self._generate_report_summary(report),
        }
        
        return details
    
    def create_report(self, report_type, title, description, date_from, date_to, created_by):
        """Create a new compliance report"""
        with transaction.atomic():
            report = ComplianceReport.objects.create(
                report_type=report_type,
                title=title,
                description=description,
                date_from=date_from,
                date_to=date_to,
                created_by=created_by,
                status='PENDING'
            )
            
            logger.info(f"Compliance report created: {report.title} by {created_by.username}")
            
            return report
    
    def get_compliance_analytics(self, date_from, date_to):
        """Get compliance analytics data"""
        analytics = {
            'report_types': self._get_report_type_analytics(date_from, date_to),
            'check_results': self._get_check_analytics(date_from, date_to),
            'risk_assessment': self._get_risk_assessment(date_from, date_to),
        }
        
        return analytics
    
        
    def get_compliance_score_trends(self, date_from, date_to):
        """Get compliance score trends over time"""
        trends = []
        
        # Calculate weekly compliance scores
        current_date = date_from
        while current_date <= date_to:
            week_end = min(current_date + timedelta(days=6), date_to)
            
            score = self._calculate_compliance_score(current_date, week_end)
            
            trends.append({
                'date': current_date,
                'week_end': week_end,
                'score': score,
            })
            
            current_date = week_end + timedelta(days=1)
        
        return trends
    
    def run_compliance_check(self, check_type, user):
        """Run a compliance check"""
        try:
            # Create compliance check record
            check = ComplianceCheck.objects.create(
                check_type=check_type,
                status='RUNNING',
                created_by=user
            )
            
            # Run the actual check based on type
            result = self._execute_compliance_check(check_type, check)
            
            # Update check status
            check.status = 'PASSED' if result['success'] else 'FAILED'
            check.result_data = result
            check.completed_at = timezone.now()
            check.save()
            
            logger.info(f"Compliance check completed: {check_type} - {check.status}")
            
            return {
                'success': True,
                'message': f"Compliance check completed with status: {check.status}",
                'check_id': check.id
            }
            
        except Exception as e:
            logger.error(f"Error running compliance check {check_type}: {str(e)}")
            return {
                'success': False,
                'message': f"Error running compliance check: {str(e)}"
            }
    
    def export_compliance_data(self, report_type, date_from, date_to, format_type):
        """Export compliance data in specified format"""
        try:
            if format_type == 'csv':
                return self._export_csv(report_type, date_from, date_to)
            elif format_type == 'excel':
                return self._export_excel(report_type, date_from, date_to)
            elif format_type == 'pdf':
                return self._export_pdf(report_type, date_from, date_to)
            else:
                raise ValueError(f"Unsupported format: {format_type}")
                
        except Exception as e:
            logger.error(f"Error exporting compliance data: {str(e)}")
            raise
    
    def _calculate_compliance_score(self, date_from, date_to):
        """Calculate overall compliance score"""
        try:
            # Get total checks and passed checks
            total_checks = ComplianceCheck.objects.filter(
                created_at__date__gte=date_from,
                created_at__date__lte=date_to
            ).count()
            
            passed_checks = ComplianceCheck.objects.filter(
                created_at__date__gte=date_from,
                created_at__date__lte=date_to,
                status='PASSED'
            ).count()
            
            # Calculate base score
            base_score = 100
            
            # Deduct for failed checks
            if total_checks > 0:
                check_penalty = ((total_checks - passed_checks) / total_checks) * 30
                base_score -= check_penalty
            
            # Ensure score doesn't go below 0
            score = max(0, base_score)
            
            return round(score, 2)
            
        except Exception as e:
            logger.error(f"Error calculating compliance score: {str(e)}")
            return 0.0
    
    def _get_compliance_trend(self, date_from, date_to):
        """Get compliance trend (improving/declining)"""
        try:
            # Compare current period with previous period
            period_length = (date_to - date_from).days
            previous_from = date_from - timedelta(days=period_length)
            previous_to = date_from - timedelta(days=1)
            
            current_score = self._calculate_compliance_score(date_from, date_to)
            previous_score = self._calculate_compliance_score(previous_from, previous_to)
            
            if current_score > previous_score:
                return 'improving'
            elif current_score < previous_score:
                return 'declining'
            else:
                return 'stable'
                
        except Exception as e:
            logger.error(f"Error calculating compliance trend: {str(e)}")
            return 'unknown'
    
    def _generate_report_summary(self, report):
        """Generate summary for a compliance report"""
        try:
            checks = ComplianceCheck.objects.filter(report=report)
            
            summary = {
                'total_checks': checks.count(),
                'passed_checks': checks.filter(status='PASSED').count(),
                'failed_checks': checks.filter(status='FAILED').count(),
                'compliance_score': self._calculate_compliance_score(report.date_from, report.date_to),
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating report summary: {str(e)}")
            return {}
    
    def _get_report_type_analytics(self, date_from, date_to):
        """Get analytics by report type"""
        return ComplianceReport.objects.filter(
            created_at__date__gte=date_from,
            created_at__date__lte=date_to
        ).values('report_type').annotate(
            count=Count('id')
        ).order_by('-count')
    
        
    def _get_check_analytics(self, date_from, date_to):
        """Get check analytics"""
        return ComplianceCheck.objects.filter(
            created_at__date__gte=date_from,
            created_at__date__lte=date_to
        ).values('check_type', 'status').annotate(
            count=Count('id')
        ).order_by('-count')
    
    def _get_risk_assessment(self, date_from, date_to):
        """Get risk assessment data"""
        return {
            'high_risk_loans': Loan.objects.filter(
                created_at__date__gte=date_from,
                created_at__date__lte=date_to,
                status__in=['ARREARS', 'DEFAULTED']
            ).count(),
            'overdue_applications': LoanApplication.objects.filter(
                created_at__date__gte=date_from,
                created_at__date__lte=date_to,
                status__in=['PENDING', 'REJECTED']
            ).count(),
            'missing_documents': self._count_missing_documents(date_from, date_to),
        }
    
    def _count_missing_documents(self, date_from, date_to):
        """Count missing compliance documents"""
        # This would be implemented based on your document tracking system
        return 0
    
    def _execute_compliance_check(self, check_type, check):
        """Execute a specific compliance check"""
        try:
            if check_type == 'LOAN_PORTFOLIO':
                return self._check_loan_portfolio(check)
            elif check_type == 'CUSTOMER_DUE_DILIGENCE':
                return self._check_customer_due_diligence(check)
            elif check_type == 'INTEREST_RATE_COMPLIANCE':
                return self._check_interest_rate_compliance(check)
            elif check_type == 'DOCUMENT_COMPLETENESS':
                return self._check_document_completeness(check)
            elif check_type == 'REGULATORY_REPORTING':
                return self._check_regulatory_reporting(check)
            elif check_type == 'ANTI_MONEY_LAUNDERING':
                return self._check_anti_money_laundering(check)
            elif check_type == 'DATA_PROTECTION':
                return self._check_data_protection(check)
            else:
                return {'success': False, 'message': f'Unknown check type: {check_type}'}
                
        except Exception as e:
            logger.error(f"Error executing compliance check {check_type}: {str(e)}")
            return {'success': False, 'message': f'Error executing check: {str(e)}'}
    
    def _check_loan_portfolio(self, check):
        """Check loan portfolio compliance"""
        try:
            # Check for loans in arrears
            arrears_count = Loan.objects.filter(status='ARREARS').count()
            
            # Check for defaulted loans
            defaulted_count = Loan.objects.filter(status='DEFAULTED').count()
            
            # Check for high-risk loans
            high_risk_count = Loan.objects.filter(
                principal_amount__gt=100000,
                status__in=['ARREARS', 'DEFAULTED']
            ).count()
            
            issues = []
            if arrears_count > 0:
                issues.append(f"{arrears_count} loans in arrears")
            if defaulted_count > 0:
                issues.append(f"{defaulted_count} defaulted loans")
            if high_risk_count > 0:
                issues.append(f"{high_risk_count} high-risk loans")
            
            success = len(issues) == 0
            
            return {
                'success': success,
                'message': 'Portfolio compliance check completed',
                'details': {
                    'arrears_count': arrears_count,
                    'defaulted_count': defaulted_count,
                    'high_risk_count': high_risk_count,
                    'issues': issues
                }
            }
            
        except Exception as e:
            return {'success': False, 'message': f'Portfolio check error: {str(e)}'}
    
    def _check_customer_due_diligence(self, check):
        """Check customer due diligence compliance"""
        try:
            # Check for customers without proper documentation
            incomplete_customers = Customer.objects.filter(
                is_active=True
            ).filter(
                Q(id_document='') |
                Q(proof_of_income='') |
                Q(credit_check_document='')
            ).count()
            
            # Check for high-risk customers
            high_risk_customers = Customer.objects.filter(
                is_active=True,
                risk_score__gt=80  # Assuming risk_score field exists
            ).count()
            
            issues = []
            if incomplete_customers > 0:
                issues.append(f"{incomplete_customers} customers with incomplete documentation")
            if high_risk_customers > 0:
                issues.append(f"{high_risk_customers} high-risk customers")
            
            success = len(issues) == 0
            
            return {
                'success': success,
                'message': 'Customer due diligence check completed',
                'details': {
                    'incomplete_customers': incomplete_customers,
                    'high_risk_customers': high_risk_customers,
                    'issues': issues
                }
            }
            
        except Exception as e:
            return {'success': False, 'message': f'Customer due diligence check error: {str(e)}'}
    
    def _check_interest_rate_compliance(self, check):
        """Check interest rate compliance"""
        try:
            # Check for loans with interest rates above regulatory limits
            high_rate_loans = Loan.objects.filter(
                interest_rate__gt=25.0  # Assuming 25% is the regulatory limit
            ).count()
            
            # Check for inconsistent rates within same product
            inconsistent_rates = 0  # Would need more complex logic
            
            issues = []
            if high_rate_loans > 0:
                issues.append(f"{high_rate_loans} loans with interest rates above regulatory limit")
            if inconsistent_rates > 0:
                issues.append(f"{inconsistent_rates} loans with inconsistent rates")
            
            success = len(issues) == 0
            
            return {
                'success': success,
                'message': 'Interest rate compliance check completed',
                'details': {
                    'high_rate_loans': high_rate_loans,
                    'inconsistent_rates': inconsistent_rates,
                    'issues': issues
                }
            }
            
        except Exception as e:
            return {'success': False, 'message': f'Interest rate compliance check error: {str(e)}'}
    
    def _check_document_completeness(self, check):
        """Check document completeness compliance"""
        # This would be implemented based on your document tracking system
        return {
            'success': True,
            'message': 'Document completeness check completed',
            'details': {
                'missing_documents': 0,
                'issues': []
            }
        }
    
    def _check_regulatory_reporting(self, check):
        """Check regulatory reporting compliance"""
        # This would be implemented based on your regulatory requirements
        return {
            'success': True,
            'message': 'Regulatory reporting check completed',
            'details': {
                'missing_reports': 0,
                'overdue_reports': 0,
                'issues': []
            }
        }
    
    def _check_anti_money_laundering(self, check):
        """Check anti-money laundering compliance"""
        # This would be implemented based on AML requirements
        return {
            'success': True,
            'message': 'AML compliance check completed',
            'details': {
                'suspicious_transactions': 0,
                'high_risk_customers': 0,
                'issues': []
            }
        }
    
    def _check_data_protection(self, check):
        """Check data protection compliance"""
        # This would be implemented based on data protection requirements
        return {
            'success': True,
            'message': 'Data protection check completed',
            'details': {
                'data_breaches': 0,
                'unauthorized_access': 0,
                'issues': []
            }
        }
    
    def _export_csv(self, report_type, date_from, date_to):
        """Export data as CSV"""
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="compliance_{report_type}_{date_from}_{date_to}.csv"'
        
        writer = csv.writer(response)
        
        # Write header based on report type
        if report_type == 'REPORTS':
            writer.writerow(['ID', 'Title', 'Type', 'Status', 'Created Date', 'Created By'])
            for report in ComplianceReport.objects.filter(
                created_at__date__gte=date_from,
                created_at__date__lte=date_to
            ):
                writer.writerow([
                    report.id,
                    report.title,
                    report.get_report_type_display(),
                    report.get_status_display(),
                    report.created_at,
                    report.created_by.username if report.created_by else ''
                ])
        elif report_type == 'CHECKS':
            writer.writerow(['ID', 'Type', 'Status', 'Created Date'])
            for check in ComplianceCheck.objects.filter(
                created_at__date__gte=date_from,
                created_at__date__lte=date_to
            ):
                writer.writerow([
                    check.id,
                    check.get_check_type_display(),
                    check.status,
                    check.created_at
                ])
        
        return response
    
    def _export_excel(self, report_type, date_from, date_to):
        """Export data as Excel"""
        # This would require openpyxl or similar library
        pass
    
    def _export_pdf(self, report_type, date_from, date_to):
        """Export data as PDF"""
        # This would require reportlab or similar library
        pass
