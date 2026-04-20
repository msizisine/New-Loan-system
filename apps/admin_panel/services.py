"""
Services for superuser dashboard functionality
"""

from django.db import transaction, models
from django.utils import timezone
from django.contrib.auth.models import User, Group, Permission
from datetime import date, timedelta
from decimal import Decimal
import logging

from apps.loans.models import Loan, LoanProduct, LoanApplication
from apps.loans.models_charges import ChargeConfiguration, MonthlyCharge
from apps.customers.models import Customer
from apps.payments.models import Payment

logger = logging.getLogger(__name__)


class DashboardService:
    """Service for dashboard data and operations"""
    
    def get_system_statistics(self):
        """Get comprehensive system statistics"""
        stats = {
            'users': {
                'total': User.objects.count(),
                'active': User.objects.filter(is_active=True).count(),
                'staff': User.objects.filter(is_staff=True).count(),
                'superusers': User.objects.filter(is_superuser=True).count(),
            },
            'customers': {
                'total': Customer.objects.count(),
                'active': Customer.objects.filter(is_active=True).count(),
                'new_this_month': Customer.objects.filter(
                    created_at__gte=timezone.now() - timedelta(days=30)
                ).count(),
            },
            'loans': {
                'total': Loan.objects.count(),
                'active': Loan.objects.filter(status='ACTIVE').count(),
                'pending': Loan.objects.filter(status='PENDING_DISBURSEMENT').count(),
                'completed': Loan.objects.filter(status='COMPLETED').count(),
                'in_arrears': Loan.objects.filter(status='ARREARS').count(),
            },
            'applications': {
                'total': LoanApplication.objects.count(),
                'pending': LoanApplication.objects.filter(status='PENDING').count(),
                'approved': LoanApplication.objects.filter(status='APPROVED').count(),
                'rejected': LoanApplication.objects.filter(status='REJECTED').count(),
                'new_today': LoanApplication.objects.filter(
                    created_at__date=timezone.now().date()
                ).count(),
            },
            'payments': {
                'total': Payment.objects.count(),
                'total_amount': Payment.objects.aggregate(
                    total=models.Sum('amount')
                )['total'] or 0,
                'today': Payment.objects.filter(
                    payment_date__date=timezone.now().date()
                ).count(),
                'this_month': Payment.objects.filter(
                    payment_date__gte=timezone.now() - timedelta(days=30)
                ).count(),
            },
            'charges': {
                'total': MonthlyCharge.objects.count(),
                'pending': MonthlyCharge.objects.filter(status='PENDING').count(),
                'applied': MonthlyCharge.objects.filter(status='APPLIED').count(),
                'this_month': MonthlyCharge.objects.filter(
                    charge_date__gte=timezone.now() - timedelta(days=30)
                ).count(),
            },
        }
        
        # Calculate financial totals
        stats['financial'] = {
            'total_loan_amount': Loan.objects.aggregate(
                total=models.Sum('principal_amount')
            )['total'] or 0,
            'total_disbursed': Loan.objects.aggregate(
                total=models.Sum('amount_disbursed')
            )['total'] or 0,
            'total_outstanding': Loan.objects.aggregate(
                total=models.Sum('balance_outstanding')
            )['total'] or 0,
            'total_repaid': Payment.objects.aggregate(
                total=models.Sum('amount')
            )['total'] or 0,
        }
        
        return stats
    
    def get_recent_activity(self):
        """Get recent system activity"""
        activity = []
        
        # Recent loan applications
        recent_apps = LoanApplication.objects.select_related('customer').order_by('-created_at')[:5]
        for app in recent_apps:
            activity.append({
                'type': 'application',
                'description': f'New application from {app.customer.full_name}',
                'amount': app.requested_amount,
                'date': app.created_at,
                'status': app.get_status_display(),
            })
        
        # Recent loan approvals
        recent_loans = Loan.objects.select_related('customer').order_by('-created_at')[:5]
        for loan in recent_loans:
            activity.append({
                'type': 'loan',
                'description': f'Loan created for {loan.customer.full_name}',
                'amount': loan.principal_amount,
                'date': loan.created_at,
                'status': loan.get_status_display(),
            })
        
        # Recent payments
        recent_payments = Payment.objects.select_related('loan__customer').order_by('-payment_date')[:5]
        for payment in recent_payments:
            activity.append({
                'type': 'payment',
                'description': f'Payment from {payment.loan.customer.full_name}',
                'amount': payment.amount,
                'date': payment.payment_date,
                'status': payment.get_status_display(),
            })
        
        # Sort by date
        activity.sort(key=lambda x: x['date'], reverse=True)
        
        return activity[:10]  # Return top 10 activities
    
    def get_system_health(self):
        """Get system health indicators"""
        health = {
            'database': {
                'status': 'healthy',
                'connections': 1,  # Would check actual DB connections
            },
            'storage': {
                'status': 'healthy',
                'used_space': '2.5 GB',  # Would check actual storage
                'total_space': '100 GB',
            },
            'performance': {
                'status': 'healthy',
                'response_time': '250ms',  # Would check actual response time
                'cpu_usage': '15%',
            },
            'errors': {
                'count': 0,  # Would check error logs
                'recent_errors': [],
            },
        }
        
        return health
    
    def get_financial_summary(self):
        """Get financial summary for dashboard"""
        today = timezone.now().date()
        month_start = today.replace(day=1)
        
        summary = {
            'today': {
                'applications': LoanApplication.objects.filter(created_at__date=today).count(),
                'loans_disbursed': Loan.objects.filter(disbursement_date=today).count(),
                'payments_received': Payment.objects.filter(payment_date__date=today).count(),
                'revenue': Payment.objects.filter(payment_date__date=today).aggregate(
                    total=models.Sum('amount')
                )['total'] or 0,
            },
            'this_month': {
                'applications': LoanApplication.objects.filter(created_at__gte=month_start).count(),
                'loans_disbursed': Loan.objects.filter(disbursement_date__gte=month_start).count(),
                'payments_received': Payment.objects.filter(payment_date__gte=month_start).count(),
                'revenue': Payment.objects.filter(payment_date__gte=month_start).aggregate(
                    total=models.Sum('amount')
                )['total'] or 0,
            },
            'portfolio': {
                'total_loans': Loan.objects.count(),
                'active_loans': Loan.objects.filter(status='ACTIVE').count(),
                'total_portfolio': Loan.objects.aggregate(
                    total=models.Sum('principal_amount')
                )['total'] or 0,
                'outstanding_balance': Loan.objects.aggregate(
                    total=models.Sum('balance_outstanding')
                )['total'] or 0,
            },
        }
        
        return summary
    
    def get_analytics_data(self, date_from, date_to):
        """Get analytics data for reporting"""
        analytics = {
            'loan_trends': self._get_loan_trends(date_from, date_to),
            'payment_trends': self._get_payment_trends(date_from, date_to),
            'customer_demographics': self._get_customer_demographics(),
            'product_performance': self._get_product_performance(date_from, date_to),
        }
        
        return analytics
    
    def _get_loan_trends(self, date_from, date_to):
        """Get loan application and approval trends"""
        # Daily loan applications
        applications = LoanApplication.objects.filter(
            created_at__date__gte=date_from,
            created_at__date__lte=date_to
        ).extra({
            'date': 'date(created_at)'
        }).values('date').annotate(
            count=models.Count('id')
        ).order_by('date')
        
        # Daily loan approvals
        approvals = Loan.objects.filter(
            created_at__date__gte=date_from,
            created_at__date__lte=date_to
        ).extra({
            'date': 'date(created_at)'
        }).values('date').annotate(
            count=models.Count('id')
        ).order_by('date')
        
        return {
            'applications': list(applications),
            'approvals': list(approvals),
        }
    
    def _get_payment_trends(self, date_from, date_to):
        """Get payment trends"""
        payments = Payment.objects.filter(
            payment_date__date__gte=date_from,
            payment_date__date__lte=date_to
        ).extra({
            'date': 'date(payment_date)'
        }).values('date').annotate(
            count=models.Count('id'),
            amount=models.Sum('amount')
        ).order_by('date')
        
        return list(payments)
    
    def _get_customer_demographics(self):
        """Get customer demographics"""
        demographics = {
            'by_status': Customer.objects.values('is_active').annotate(
                count=models.Count('id')
            ),
            'by_registration_month': Customer.objects.extra({
                'month': 'date(created_at)'
            }).values('month').annotate(
                count=models.Count('id')
            ).order_by('-month')[:12],
        }
        
        return demographics
    
    def _get_product_performance(self, date_from, date_to):
        """Get loan product performance"""
        performance = LoanProduct.objects.annotate(
            loan_count=models.Count('loan'),
            total_amount=models.Sum('loan__principal_amount'),
            avg_amount=models.Avg('loan__principal_amount')
        ).order_by('-loan_count')
        
        return list(performance)
    
    def process_bulk_action(self, action, target_type, target_ids, user):
        """Process bulk operations"""
        results = {
            'success': 0,
            'failed': 0,
            'errors': []
        }
        
        try:
            if action == 'activate_users' and target_type == 'users':
                for user_id in target_ids:
                    try:
                        user_obj = User.objects.get(id=user_id)
                        user_obj.is_active = True
                        user_obj.save()
                        results['success'] += 1
                    except Exception as e:
                        results['failed'] += 1
                        results['errors'].append(f'User {user_id}: {str(e)}')
            
            elif action == 'deactivate_users' and target_type == 'users':
                for user_id in target_ids:
                    try:
                        user_obj = User.objects.get(id=user_id)
                        if user_obj.is_superuser:
                            results['errors'].append(f'Cannot deactivate superuser {user_id}')
                            results['failed'] += 1
                        else:
                            user_obj.is_active = False
                            user_obj.save()
                            results['success'] += 1
                    except Exception as e:
                        results['failed'] += 1
                        results['errors'].append(f'User {user_id}: {str(e)}')
            
            # Add more bulk actions as needed
            
        except Exception as e:
            results['errors'].append(f'Bulk operation failed: {str(e)}')
        
        return results


class UserManagementService:
    """Service for user management operations"""
    
    def create_staff_user(self, username, email, first_name, last_name, groups, permissions):
        """Create a new staff user"""
        with transaction.atomic():
            user = User.objects.create_user(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                is_staff=True
            )
            
            # Set groups
            if groups:
                user.groups.set(groups)
            
            # Set permissions
            if permissions:
                user.user_permissions.set(permissions)
            
            logger.info(f"Created staff user: {username}")
            return user
    
    def update_staff_user(self, user, groups, permissions, is_active=True):
        """Update staff user"""
        with transaction.atomic():
            user.is_staff = True
            user.is_active = is_active
            user.save()
            
            # Update groups
            if groups:
                user.groups.set(groups)
            
            # Update permissions
            if permissions:
                user.user_permissions.set(permissions)
            
            logger.info(f"Updated staff user: {user.username}")
    
    def toggle_user_status(self, user):
        """Toggle user active status"""
        if user.is_superuser:
            raise ValueError("Cannot deactivate superuser")
        
        user.is_active = not user.is_active
        user.save()
        
        status = "activated" if user.is_active else "deactivated"
        logger.info(f"User {user.username} {status}")
    
    def get_staff_users(self, search='', group='', status=''):
        """Get filtered staff users"""
        queryset = User.objects.filter(is_staff=True).select_related('groups')
        
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) |
                Q(email__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search)
            )
        
        if group:
            queryset = queryset.filter(groups__name=group)
        
        if status:
            if status == 'active':
                queryset = queryset.filter(is_active=True)
            elif status == 'inactive':
                queryset = queryset.filter(is_active=False)
        
        return queryset.order_by('-date_joined')
    
    def get_user_statistics(self):
        """Get user statistics"""
        stats = {
            'total_users': User.objects.count(),
            'active_users': User.objects.filter(is_active=True).count(),
            'staff_users': User.objects.filter(is_staff=True).count(),
            'superusers': User.objects.filter(is_superuser=True).count(),
            'new_users_this_month': User.objects.filter(
                date_joined__gte=timezone.now() - timedelta(days=30)
            ).count(),
        }
        
        # Group statistics
        stats['by_group'] = Group.objects.annotate(
            user_count=models.Count('user')
        ).order_by('-user_count')
        
        return stats


class RateManagementService:
    """Service for rate and charge management"""
    
    def get_current_rates(self):
        """Get current interest rates and charges"""
        rates = {}
        
        # Get loan products with current rates
        products = LoanProduct.objects.filter(is_active=True)
        rates['loan_products'] = []
        
        for product in products:
            rates['loan_products'].append({
                'id': product.id,
                'name': product.name,
                'interest_rate': product.interest_rate,
                'initiation_fee': product.initiation_fee,
                'service_fee': product.service_fee,
            })
        
        # Get charge configurations
        charge_configs = ChargeConfiguration.objects.filter(
            Q(effective_to__gte=date.today()) | Q(effective_to__isnull=True),
            effective_from__lte=date.today()
        )
        
        rates['charges'] = []
        for config in charge_configs:
            rates['charges'].append({
                'type': config.get_config_type_display(),
                'value': config.value,
                'description': config.description,
                'effective_from': config.effective_from,
                'effective_to': config.effective_to,
            })
        
        return rates
    
    def get_rate_history(self):
        """Get rate change history"""
        # This would typically come from a rate history table
        # For now, return recent charge configurations
        history = ChargeConfiguration.objects.order_by('-created_at')[:20]
        
        return history
    
    def update_interest_rate(self, product_id, new_rate, effective_date, reason, updated_by):
        """Update interest rate for a loan product"""
        with transaction.atomic():
            product = LoanProduct.objects.get(id=product_id)
            old_rate = product.interest_rate
            
            product.interest_rate = new_rate
            product.save()
            
            # Log the rate change
            logger.info(f"Interest rate updated for {product.name}: {old_rate}% -> {new_rate}% by {updated_by.username}")
            
            return product
    
    def get_charge_configurations(self):
        """Get all charge configurations"""
        return ChargeConfiguration.objects.all().order_by('config_type')
    
    def update_charge_config(self, config, updated_by):
        """Update charge configuration"""
        with transaction.atomic():
            config.created_by = updated_by
            config.save()
            
            logger.info(f"Charge configuration updated: {config.get_config_type_display()} = {config.value} by {updated_by.username}")
            
            return config
