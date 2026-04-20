"""
Payment reminder models for automated payment notifications
"""

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
import uuid

from apps.loans.models import Loan
from apps.customers.models import Customer


class PaymentReminder(models.Model):
    """Payment reminder for upcoming or overdue payments"""
    
    REMINDER_TYPES = [
        ('UPCOMING', 'Upcoming Payment'),
        ('DUE_TODAY', 'Payment Due Today'),
        ('OVERDUE', 'Overdue Payment'),
        ('LATE_PAYMENT', 'Late Payment'),
        ('FINAL_NOTICE', 'Final Notice'),
        ('CUSTOM', 'Custom Reminder'),
    ]
    
    CHANNELS = [
        ('EMAIL', 'Email'),
        ('SMS', 'SMS'),
        ('WHATSAPP', 'WhatsApp'),
        ('PUSH', 'Push Notification'),
        ('CALL', 'Phone Call'),
    ]
    
    STATUSES = [
        ('PENDING', 'Pending'),
        ('SENT', 'Sent'),
        ('DELIVERED', 'Delivered'),
        ('FAILED', 'Failed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='payment_reminders')
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='payment_reminders')
    
    reminder_type = models.CharField(max_length=20, choices=REMINDER_TYPES)
    channel = models.CharField(max_length=20, choices=CHANNELS)
    status = models.CharField(max_length=20, choices=STATUSES, default='PENDING')
    
    scheduled_date = models.DateTimeField()
    due_date = models.DateField()
    amount_due = models.DecimalField(max_digits=12, decimal_places=2)
    days_overdue = models.IntegerField(default=0)
    
    # Contact information
    recipient_email = models.EmailField(blank=True, null=True)
    recipient_phone = models.CharField(max_length=20, blank=True, null=True)
    
    # Content
    subject = models.CharField(max_length=200)
    message = models.TextField()
    template_name = models.CharField(max_length=100, blank=True)
    
    # Tracking
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    clicked_at = models.DateTimeField(null=True, blank=True)
    
    # Response tracking
    response_received = models.BooleanField(default=False)
    response_date = models.DateTimeField(null=True, blank=True)
    response_details = models.JSONField(default=dict, blank=True)
    
    # Error handling
    error_message = models.TextField(blank=True)
    retry_count = models.IntegerField(default=0)
    max_retries = models.IntegerField(default=3)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        db_table = 'payment_reminders'
        ordering = ['-scheduled_date']
        indexes = [
            models.Index(fields=['loan', 'scheduled_date']),
            models.Index(fields=['customer', 'status']),
            models.Index(fields=['reminder_type', 'status']),
            models.Index(fields=['scheduled_date', 'status']),
        ]
    
    def __str__(self):
        return f"{self.reminder_type} - {self.customer.full_name} - {self.due_date}"
    
    def mark_sent(self):
        """Mark reminder as sent"""
        self.status = 'SENT'
        self.sent_at = timezone.now()
        self.save()
    
    def mark_delivered(self):
        """Mark reminder as delivered"""
        self.status = 'DELIVERED'
        self.delivered_at = timezone.now()
        self.save()
    
    def mark_opened(self):
        """Mark reminder as opened"""
        self.opened_at = timezone.now()
        self.save()
    
    def mark_clicked(self):
        """Mark reminder as clicked"""
        self.clicked_at = timezone.now()
        self.save()
    
    def mark_failed(self, error_message):
        """Mark reminder as failed"""
        self.status = 'FAILED'
        self.error_message = error_message
        self.retry_count += 1
        self.save()
    
    def can_retry(self):
        """Check if reminder can be retried"""
        return self.retry_count < self.max_retries and self.status == 'FAILED'
    
    def get_recipient_contact(self):
        """Get the appropriate contact information for the channel"""
        if self.channel == 'EMAIL':
            return self.recipient_email or self.customer.email
        elif self.channel in ['SMS', 'WHATSAPP']:
            return self.recipient_phone or self.customer.phone
        return None


class ReminderTemplate(models.Model):
    """Template for payment reminder messages"""
    
    REMINDER_TYPES = [
        ('UPCOMING', 'Upcoming Payment'),
        ('DUE_TODAY', 'Payment Due Today'),
        ('OVERDUE', 'Overdue Payment'),
        ('LATE_PAYMENT', 'Late Payment'),
        ('FINAL_NOTICE', 'Final Notice'),
    ]
    
    CHANNELS = [
        ('EMAIL', 'Email'),
        ('SMS', 'SMS'),
        ('WHATSAPP', 'WhatsApp'),
        ('PUSH', 'Push Notification'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    reminder_type = models.CharField(max_length=20, choices=REMINDER_TYPES)
    channel = models.CharField(max_length=20, choices=CHANNELS)
    
    # Template content
    subject_template = models.CharField(max_length=200)
    message_template = models.TextField()
    
    # Template variables documentation
    variables_help = models.TextField(
        help_text="Available variables: {customer_name}, {loan_number}, {amount_due}, "
        "{due_date}, {days_overdue}, {late_fee}, {total_due}, {company_name}, "
        "{payment_url}, {contact_phone}, {contact_email}"
    )
    
    # Settings
    is_active = models.BooleanField(default=True)
    days_before_due = models.IntegerField(
        default=3,
        help_text="Days before due date to send this reminder"
    )
    days_after_due = models.IntegerField(
        default=0,
        help_text="Days after due date to send this reminder (0 for before due)"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        db_table = 'reminder_templates'
        unique_together = ['reminder_type', 'channel']
        ordering = ['reminder_type', 'channel']
    
    def __str__(self):
        return f"{self.name} - {self.reminder_type} ({self.channel})"
    
    def render_subject(self, context):
        """Render subject template with context"""
        return self.subject_template.format(**context)
    
    def render_message(self, context):
        """Render message template with context"""
        return self.message_template.format(**context)


class ReminderConfiguration(models.Model):
    """System configuration for payment reminders"""
    
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    
    # General settings
    enable_reminders = models.BooleanField(default=True)
    enable_sms = models.BooleanField(default=True)
    enable_email = models.BooleanField(default=True)
    enable_whatsapp = models.BooleanField(default=False)
    
    # Timing settings
    upcoming_reminder_days = models.IntegerField(
        default=3,
        validators=[MinValueValidator(0), MaxValueValidator(30)]
    )
    due_today_reminder = models.BooleanField(default=True)
    overdue_reminder_frequency = models.IntegerField(
        default=7,
        help_text="Days between overdue reminders"
    )
    final_notice_days = models.IntegerField(
        default=30,
        help_text="Days after due date to send final notice"
    )
    
    # Business hours
    send_during_business_hours = models.BooleanField(default=True)
    business_hours_start = models.TimeField(default='09:00')
    business_hours_end = models.TimeField(default='17:00')
    send_on_weekends = models.BooleanField(default=False)
    
    # Retry settings
    max_retry_attempts = models.IntegerField(default=3)
    retry_delay_minutes = models.IntegerField(default=60)
    
    # Rate limiting
    max_reminders_per_hour = models.IntegerField(
        default=100,
        help_text="Maximum reminders to send per hour"
    )
    
    # Company information
    company_name = models.CharField(max_length=100, default='Lesedi Cash')
    company_phone = models.CharField(max_length=20, default='+27 12 345 6789')
    company_email = models.EmailField(default='support@lesedicash.co.za')
    company_website = models.URLField(blank=True)
    
    # Payment URL
    payment_portal_url = models.URLField(
        default='https://portal.lesedicash.co.za/pay',
        help_text="URL for payment portal"
    )
    
    # Metadata
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        db_table = 'reminder_configurations'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def is_business_hours(self, check_time=None):
        """Check if current time is within business hours"""
        if not self.send_during_business_hours:
            return True
        
        if check_time is None:
            check_time = timezone.now()
        
        # Check if it's a weekend
        if not self.send_on_weekends and check_time.weekday() >= 5:
            return False
        
        # Check time range
        current_time = check_time.time()
        return self.business_hours_start <= current_time <= self.business_hours_end
    
    def get_next_business_time(self, from_time=None):
        """Get the next valid business time for sending reminders"""
        if from_time is None:
            from_time = timezone.now()
        
        # If business hours are not enforced, return current time
        if not self.send_during_business_hours:
            return from_time
        
        # Check if current time is within business hours
        if self.is_business_hours(from_time):
            return from_time
        
        # Find next business day and time
        next_time = from_time
        while True:
            # Move to next day if needed
            if next_time.time() > self.business_hours_end:
                next_time = (next_time + timezone.timedelta(days=1)).replace(
                    hour=self.business_hours_start.hour,
                    minute=self.business_hours_start.minute,
                    second=0,
                    microsecond=0
                )
            
            # Check if it's a business day
            if self.send_on_weekends or next_time.weekday() < 5:
                # Check if it's within business hours
                if self.business_hours_start <= next_time.time() <= self.business_hours_end:
                    return next_time
            
            # Move to next day
            next_time = (next_time + timezone.timedelta(days=1)).replace(
                hour=self.business_hours_start.hour,
                minute=self.business_hours_start.minute,
                second=0,
                microsecond=0
            )


class ReminderLog(models.Model):
    """Log of all reminder activities"""
    
    ACTIONS = [
        ('CREATED', 'Created'),
        ('SENT', 'Sent'),
        ('DELIVERED', 'Delivered'),
        ('OPENED', 'Opened'),
        ('CLICKED', 'Clicked'),
        ('FAILED', 'Failed'),
        ('RETRIED', 'Retried'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    reminder = models.ForeignKey(PaymentReminder, on_delete=models.CASCADE, related_name='logs')
    action = models.CharField(max_length=20, choices=ACTIONS)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    # Details
    details = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    
    # System information
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    class Meta:
        db_table = 'reminder_logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['reminder', 'timestamp']),
            models.Index(fields=['action', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.action} - {self.reminder.id}"


class ReminderResponse(models.Model):
    """Track customer responses to reminders"""
    
    RESPONSE_TYPES = [
        ('PAID', 'Payment Made'),
        ('CONTACTED', 'Customer Contacted'),
        ('DISPUTE', 'Payment Disputed'),
        ('ARRANGEMENT', 'Payment Arrangement'),
        ('IGNORED', 'Ignored'),
    ]
    
    reminder = models.ForeignKey(PaymentReminder, on_delete=models.CASCADE, related_name='responses')
    response_type = models.CharField(max_length=20, choices=RESPONSE_TYPES)
    response_date = models.DateTimeField(auto_now_add=True)
    
    # Response details
    notes = models.TextField(blank=True)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'reminder_responses'
        ordering = ['-response_date']
    
    def __str__(self):
        return f"{self.response_type} - {self.reminder.id}"
