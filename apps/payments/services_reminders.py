"""
Payment reminder service for scheduling and sending automated payment reminders
"""

from django.db import transaction
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib.auth.models import User
from datetime import date, timedelta
from decimal import Decimal
import logging
import json

from .models_reminders import (
    PaymentReminder, ReminderTemplate, ReminderConfiguration, 
    ReminderLog, ReminderResponse
)
from apps.loans.models import Loan
from apps.payments.models import Payment, PaymentSchedule
from apps.customers.models import Customer

logger = logging.getLogger(__name__)


class PaymentReminderService:
    """Service for managing payment reminders"""
    
    def __init__(self):
        self.config = self.get_active_configuration()
    
    def get_active_configuration(self):
        """Get active reminder configuration"""
        try:
            return ReminderConfiguration.objects.get(is_active=True)
        except ReminderConfiguration.DoesNotExist:
            # Create default configuration
            return ReminderConfiguration.objects.create(
                name='Default Configuration',
                description='Default payment reminder configuration'
            )
    
    def generate_reminders(self, target_date=None):
        """Generate payment reminders for target date"""
        if target_date is None:
            target_date = timezone.now().date()
        
        generated_count = 0
        
        try:
            # Get active loans with payment schedules
            active_loans = Loan.objects.filter(
                status__in=['ACTIVE', 'ARREARS']
            ).select_related('customer')
            
            for loan in active_loans:
                # Check if loan has payment schedule
                try:
                    payment_schedule = PaymentSchedule.objects.filter(
                        loan=loan,
                        is_paid=False
                    ).order_by('installment_number').first()
                    
                    if payment_schedule:
                        # Generate reminders based on schedule
                        reminders = self._generate_loan_reminders(loan, payment_schedule, target_date)
                        generated_count += len(reminders)
                
                except Exception as e:
                    logger.error(f"Error generating reminders for loan {loan.id}: {str(e)}")
                    continue
            
            logger.info(f"Generated {generated_count} payment reminders for {target_date}")
            return generated_count
            
        except Exception as e:
            logger.error(f"Error generating payment reminders: {str(e)}")
            return 0
    
    def _generate_loan_reminders(self, loan, payment_schedule, target_date):
        """Generate reminders for a specific loan"""
        reminders = []
        
        # Calculate days until due
        days_until_due = (payment_schedule.due_date - target_date).days
        days_overdue = max(0, -days_until_due)
        
        # Determine reminder type based on timing
        if days_until_due > 0:
            # Upcoming payment
            if days_until_due <= self.config.upcoming_reminder_days:
                reminder_type = 'UPCOMING'
            else:
                return reminders  # Too early for reminder
        
        elif days_until_due == 0:
            # Payment due today
            reminder_type = 'DUE_TODAY'
        
        elif days_overdue > 0:
            # Overdue payment
            if days_overdue < 7:
                reminder_type = 'OVERDUE'
            elif days_overdue < 30:
                reminder_type = 'LATE_PAYMENT'
            else:
                reminder_type = 'FINAL_NOTICE'
        
        else:
            return reminders
        
        # Check if reminder already exists for this date and type
        existing_reminder = PaymentReminder.objects.filter(
            loan=loan,
            reminder_type=reminder_type,
            due_date=payment_schedule.due_date,
            scheduled_date__date=target_date
        ).first()
        
        if existing_reminder:
            return reminders  # Reminder already exists
        
        # Generate reminders for each enabled channel
        channels = []
        if self.config.enable_email:
            channels.append('EMAIL')
        if self.config.enable_sms:
            channels.append('SMS')
        if self.config.enable_whatsapp:
            channels.append('WHATSAPP')
        
        for channel in channels:
            reminder = self._create_reminder(
                loan=loan,
                payment_schedule=payment_schedule,
                reminder_type=reminder_type,
                channel=channel,
                target_date=target_date,
                days_overdue=days_overdue
            )
            
            if reminder:
                reminders.append(reminder)
        
        return reminders
    
    def _create_reminder(self, loan, payment_schedule, reminder_type, channel, target_date, days_overdue):
        """Create a single payment reminder"""
        try:
            # Get template
            template = self._get_template(reminder_type, channel)
            if not template:
                logger.warning(f"No template found for {reminder_type} via {channel}")
                return None
            
            # Calculate scheduled time
            scheduled_datetime = timezone.make_aware(
                timezone.datetime.combine(target_date, timezone.datetime.min.time())
            )
            
            # Adjust for business hours
            if self.config.send_during_business_hours:
                scheduled_datetime = self.config.get_next_business_time(scheduled_datetime)
            
            # Prepare context for template
            context = self._prepare_template_context(
                loan, payment_schedule, reminder_type, days_overdue
            )
            
            # Render templates
            subject = template.render_subject(context)
            message = template.render_message(context)
            
            # Create reminder
            reminder = PaymentReminder.objects.create(
                loan=loan,
                customer=loan.customer,
                reminder_type=reminder_type,
                channel=channel,
                scheduled_date=scheduled_datetime,
                due_date=payment_schedule.due_date,
                amount_due=payment_schedule.installment_amount,
                days_overdue=days_overdue,
                recipient_email=loan.customer.email,
                recipient_phone=loan.customer.phone,
                subject=subject,
                message=message,
                template_name=template.name
            )
            
            # Log creation
            ReminderLog.objects.create(
                reminder=reminder,
                action='CREATED',
                details={
                    'template': template.name,
                    'scheduled_date': scheduled_datetime.isoformat()
                }
            )
            
            return reminder
            
        except Exception as e:
            logger.error(f"Error creating reminder: {str(e)}")
            return None
    
    def _get_template(self, reminder_type, channel):
        """Get appropriate template for reminder type and channel"""
        try:
            return ReminderTemplate.objects.get(
                reminder_type=reminder_type,
                channel=channel,
                is_active=True
            )
        except ReminderTemplate.DoesNotExist:
            return None
    
    def _prepare_template_context(self, loan, payment_schedule, reminder_type, days_overdue):
        """Prepare context for template rendering"""
        # Calculate late fee if overdue
        late_fee = Decimal('0')
        if days_overdue > 0:
            late_fee = payment_schedule.late_fee or Decimal('0')
        
        # Calculate total due
        total_due = payment_schedule.installment_amount + late_fee
        
        return {
            'customer_name': loan.customer.full_name,
            'loan_number': f"LN{loan.id:06d}",
            'amount_due': payment_schedule.installment_amount,
            'due_date': payment_schedule.due_date.strftime('%Y-%m-%d'),
            'days_overdue': days_overdue,
            'late_fee': late_fee,
            'total_due': total_due,
            'company_name': self.config.company_name,
            'payment_url': f"{self.config.payment_portal_url}?loan={loan.id}",
            'contact_phone': self.config.company_phone,
            'contact_email': self.config.company_email,
            'reminder_type': reminder_type,
            'installment_number': payment_schedule.installment_number
        }
    
    def send_pending_reminders(self):
        """Send all pending reminders scheduled for now"""
        sent_count = 0
        failed_count = 0
        
        try:
            # Get pending reminders scheduled for now or earlier
            now = timezone.now()
            pending_reminders = PaymentReminder.objects.filter(
                status='PENDING',
                scheduled_date__lte=now
            ).select_related('loan', 'customer')
            
            for reminder in pending_reminders:
                try:
                    # Check rate limiting
                    if not self._check_rate_limit():
                        logger.warning("Rate limit reached, skipping reminder sending")
                        break
                    
                    # Send reminder
                    success = self._send_reminder(reminder)
                    
                    if success:
                        sent_count += 1
                    else:
                        failed_count += 1
                
                except Exception as e:
                    logger.error(f"Error sending reminder {reminder.id}: {str(e)}")
                    failed_count += 1
                    continue
            
            logger.info(f"Sent {sent_count} reminders, {failed_count} failed")
            return {'sent': sent_count, 'failed': failed_count}
            
        except Exception as e:
            logger.error(f"Error sending pending reminders: {str(e)}")
            return {'sent': 0, 'failed': 0}
    
    def _send_reminder(self, reminder):
        """Send a single reminder"""
        try:
            success = False
            
            if reminder.channel == 'EMAIL':
                success = self._send_email_reminder(reminder)
            elif reminder.channel == 'SMS':
                success = self._send_sms_reminder(reminder)
            elif reminder.channel == 'WHATSAPP':
                success = self._send_whatsapp_reminder(reminder)
            else:
                logger.warning(f"Unsupported channel: {reminder.channel}")
                return False
            
            if success:
                reminder.mark_sent()
                ReminderLog.objects.create(
                    reminder=reminder,
                    action='SENT',
                    details={'channel': reminder.channel}
                )
                return True
            else:
                reminder.mark_failed("Failed to send reminder")
                return False
                
        except Exception as e:
            logger.error(f"Error sending reminder {reminder.id}: {str(e)}")
            reminder.mark_failed(str(e))
            return False
    
    def _send_email_reminder(self, reminder):
        """Send email reminder"""
        try:
            recipient = reminder.get_recipient_contact()
            if not recipient:
                logger.error(f"No email address for reminder {reminder.id}")
                return False
            
            # Send email
            send_mail(
                subject=reminder.subject,
                message=reminder.message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                fail_silently=False
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending email reminder: {str(e)}")
            return False
    
    def _send_sms_reminder(self, reminder):
        """Send SMS reminder"""
        try:
            recipient = reminder.get_recipient_contact()
            if not recipient:
                logger.error(f"No phone number for reminder {reminder.id}")
                return False
            
            # This would integrate with an SMS service
            # For now, just log the SMS
            logger.info(f"SMS would be sent to {recipient}: {reminder.message}")
            
            # Simulate SMS sending success
            return True
            
        except Exception as e:
            logger.error(f"Error sending SMS reminder: {str(e)}")
            return False
    
    def _send_whatsapp_reminder(self, reminder):
        """Send WhatsApp reminder"""
        try:
            recipient = reminder.get_recipient_contact()
            if not recipient:
                logger.error(f"No phone number for reminder {reminder.id}")
                return False
            
            # This would integrate with a WhatsApp service
            # For now, just log the WhatsApp message
            logger.info(f"WhatsApp message would be sent to {recipient}: {reminder.message}")
            
            # Simulate WhatsApp sending success
            return True
            
        except Exception as e:
            logger.error(f"Error sending WhatsApp reminder: {str(e)}")
            return False
    
    def _check_rate_limit(self):
        """Check if rate limit is reached"""
        try:
            # Count reminders sent in the last hour
            one_hour_ago = timezone.now() - timezone.timedelta(hours=1)
            sent_count = PaymentReminder.objects.filter(
                status='SENT',
                sent_at__gte=one_hour_ago
            ).count()
            
            return sent_count < self.config.max_reminders_per_hour
            
        except Exception as e:
            logger.error(f"Error checking rate limit: {str(e)}")
            return True  # Allow sending if check fails
    
    def retry_failed_reminders(self):
        """Retry failed reminders that can be retried"""
        retried_count = 0
        
        try:
            # Get failed reminders that can be retried
            failed_reminders = PaymentReminder.objects.filter(
                status='FAILED'
            ).filter(
                retry_count__lt=models.F('max_retries')
            ).select_related('loan', 'customer')
            
            for reminder in failed_reminders:
                # Check if enough time has passed for retry
                retry_delay = timezone.timedelta(minutes=self.config.retry_delay_minutes)
                if reminder.updated_at + retry_delay <= timezone.now():
                    
                    # Reset status to pending
                    reminder.status = 'PENDING'
                    reminder.save()
                    
                    # Log retry
                    ReminderLog.objects.create(
                        reminder=reminder,
                        action='RETRIED',
                        details={'retry_count': reminder.retry_count + 1}
                    )
                    
                    retried_count += 1
            
            logger.info(f"Retried {retried_count} failed reminders")
            return retried_count
            
        except Exception as e:
            logger.error(f"Error retrying failed reminders: {str(e)}")
            return 0
    
    def get_reminder_statistics(self, date_from=None, date_to=None):
        """Get reminder statistics for a date range"""
        try:
            if date_from is None:
                date_from = timezone.now().date() - timezone.timedelta(days=30)
            if date_to is None:
                date_to = timezone.now().date()
            
            # Convert to datetime for filtering
            date_from_datetime = timezone.make_aware(
                timezone.datetime.combine(date_from, timezone.datetime.min.time())
            )
            date_to_datetime = timezone.make_aware(
                timezone.datetime.combine(date_to, timezone.datetime.max.time())
            )
            
            stats = {
                'total_reminders': PaymentReminder.objects.filter(
                    created_at__range=[date_from_datetime, date_to_datetime]
                ).count(),
                'sent': PaymentReminder.objects.filter(
                    created_at__range=[date_from_datetime, date_to_datetime],
                    status='SENT'
                ).count(),
                'delivered': PaymentReminder.objects.filter(
                    created_at__range=[date_from_datetime, date_to_datetime],
                    status='DELIVERED'
                ).count(),
                'failed': PaymentReminder.objects.filter(
                    created_at__range=[date_from_datetime, date_to_datetime],
                    status='FAILED'
                ).count(),
                'by_type': {},
                'by_channel': {}
            }
            
            # Statistics by type
            for reminder_type, _ in PaymentReminder.REMINDER_TYPES:
                stats['by_type'][reminder_type] = PaymentReminder.objects.filter(
                    created_at__range=[date_from_datetime, date_to_datetime],
                    reminder_type=reminder_type
                ).count()
            
            # Statistics by channel
            for channel, _ in PaymentReminder.CHANNELS:
                stats['by_channel'][channel] = PaymentReminder.objects.filter(
                    created_at__range=[date_from_datetime, date_to_datetime],
                    channel=channel
                ).count()
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting reminder statistics: {str(e)}")
            return {}
    
    def create_manual_reminder(self, loan_id, reminder_type, channel, message=None):
        """Create a manual reminder for a loan"""
        try:
            loan = Loan.objects.get(id=loan_id)
            
            # Get payment schedule
            payment_schedule = PaymentSchedule.objects.filter(
                loan=loan,
                is_paid=False
            ).order_by('installment_number').first()
            
            if not payment_schedule:
                return {'success': False, 'error': 'No payment schedule found'}
            
            # Calculate days overdue
            days_overdue = max(0, (timezone.now().date() - payment_schedule.due_date).days)
            
            # Create reminder
            reminder = PaymentReminder.objects.create(
                loan=loan,
                customer=loan.customer,
                reminder_type=reminder_type,
                channel=channel,
                scheduled_date=timezone.now(),
                due_date=payment_schedule.due_date,
                amount_due=payment_schedule.installment_amount,
                days_overdue=days_overdue,
                recipient_email=loan.customer.email,
                recipient_phone=loan.customer.phone,
                subject=f"Manual {reminder_type} Reminder",
                message=message or f"Manual reminder regarding your loan payment",
                template_name='MANUAL'
            )
            
            return {'success': True, 'reminder_id': reminder.id}
            
        except Loan.DoesNotExist:
            return {'success': False, 'error': 'Loan not found'}
        except Exception as e:
            logger.error(f"Error creating manual reminder: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def cancel_reminder(self, reminder_id):
        """Cancel a pending reminder"""
        try:
            reminder = PaymentReminder.objects.get(id=reminder_id)
            
            if reminder.status != 'PENDING':
                return {'success': False, 'error': 'Only pending reminders can be cancelled'}
            
            reminder.status = 'CANCELLED'
            reminder.save()
            
            # Log cancellation
            ReminderLog.objects.create(
                reminder=reminder,
                action='CANCELLED',
                details={'cancelled_at': timezone.now().isoformat()}
            )
            
            return {'success': True}
            
        except PaymentReminder.DoesNotExist:
            return {'success': False, 'error': 'Reminder not found'}
        except Exception as e:
            logger.error(f"Error cancelling reminder: {str(e)}")
            return {'success': False, 'error': str(e)}
