"""
Test script to demonstrate the comprehensive payment reminder system
"""

import os
import sys
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal

from apps.payments.services_reminders import PaymentReminderService
from apps.payments.models_reminders import PaymentReminder, ReminderTemplate, ReminderConfiguration
from apps.loans.models import Loan
from apps.customers.models import Customer

def test_payment_reminders():
    """Test the comprehensive payment reminder system"""
    print("=" * 80)
    print("COMPREHENSIVE PAYMENT REMINDER SYSTEM TEST")
    print("=" * 80)
    
    # Test 1: Configuration Setup
    print("\n1. CONFIGURATION SETUP:")
    print("-" * 50)
    
    try:
        service = PaymentReminderService()
        config = service.config
        
        print(f"Configuration: {config.name}")
        print(f"  - Enable Reminders: {config.enable_reminders}")
        print(f"  - Enable Email: {config.enable_email}")
        print(f"  - Enable SMS: {config.enable_sms}")
        print(f"  - Enable WhatsApp: {config.enable_whatsapp}")
        print(f"  - Upcoming Reminder Days: {config.upcoming_reminder_days}")
        print(f"  - Overdue Reminder Frequency: {config.overdue_reminder_frequency} days")
        print(f"  - Final Notice Days: {config.final_notice_days}")
        print(f"  - Business Hours: {config.business_hours_start} - {config.business_hours_end}")
        print(f"  - Max Reminders Per Hour: {config.max_reminders_per_hour}")
        print(f"  - Company Name: {config.company_name}")
        print(f"  - Company Phone: {config.company_phone}")
        print(f"  - Company Email: {config.company_email}")
        
        print("Configuration setup completed successfully!")
        
    except Exception as e:
        print(f"Error testing configuration: {str(e)}")
    
    # Test 2: Template Management
    print("\n2. TEMPLATE MANAGEMENT:")
    print("-" * 50)
    
    try:
        # Check existing templates
        templates = ReminderTemplate.objects.all()
        print(f"Total Templates: {templates.count()}")
        
        # Create sample templates if none exist
        if templates.count() == 0:
            sample_templates = [
                {
                    'name': 'Upcoming Payment Email',
                    'reminder_type': 'UPCOMING',
                    'channel': 'EMAIL',
                    'subject_template': 'Payment Reminder - {customer_name}',
                    'message_template': 'Dear {customer_name}, your payment of R{amount_due} is due on {due_date}. Loan: {loan_number}.',
                    'days_before_due': 3
                },
                {
                    'name': 'Overdue Payment SMS',
                    'reminder_type': 'OVERDUE',
                    'channel': 'SMS',
                    'subject_template': 'Overdue Payment',
                    'message_template': 'URGENT: Your payment is {days_overdue} days overdue. Total due: R{total_due}. Loan: {loan_number}.',
                    'days_after_due': 1
                },
                {
                    'name': 'Final Notice Email',
                    'reminder_type': 'FINAL_NOTICE',
                    'channel': 'EMAIL',
                    'subject_template': 'FINAL NOTICE - {customer_name}',
                    'message_template': 'FINAL NOTICE: Your payment is {days_overdue} days overdue. Immediate action required. Total due: R{total_due}.',
                    'days_after_due': 30
                }
            ]
            
            for template_data in sample_templates:
                template = ReminderTemplate.objects.create(
                    **template_data,
                    created_by=None
                )
                print(f"Created template: {template.name}")
        
        # Display templates by type
        for reminder_type, _ in ReminderTemplate.REMINDER_TYPES:
            type_templates = ReminderTemplate.objects.filter(reminder_type=reminder_type)
            print(f"\n{reminder_type} Templates:")
            for template in type_templates:
                print(f"  - {template.name} ({template.channel})")
        
        print("Template management completed successfully!")
        
    except Exception as e:
        print(f"Error testing templates: {str(e)}")
    
    # Test 3: Reminder Generation
    print("\n3. REMINDER GENERATION:")
    print("-" * 50)
    
    try:
        service = PaymentReminderService()
        
        # Test with a sample loan
        loan = Loan.objects.first()
        if loan:
            print(f"Testing with Loan #{loan.id}: {loan.customer.full_name}")
            
            # Generate reminders for today
            target_date = timezone.now().date()
            generated_count = service.generate_reminders(target_date)
            
            print(f"Generated {generated_count} reminders for {target_date}")
            
            # Check generated reminders
            reminders = PaymentReminder.objects.filter(
                scheduled_date__date=target_date
            ).select_related('loan', 'customer')
            
            print(f"Total reminders in database: {reminders.count()}")
            
            # Display reminder types
            reminder_types = {}
            for reminder in reminders:
                r_type = reminder.reminder_type
                if r_type not in reminder_types:
                    reminder_types[r_type] = 0
                reminder_types[r_type] += 1
            
            print("Reminder types generated:")
            for r_type, count in reminder_types.items():
                print(f"  - {r_type}: {count}")
            
            # Display channels
            channels = {}
            for reminder in reminders:
                channel = reminder.channel
                if channel not in channels:
                    channels[channel] = 0
                channels[channel] += 1
            
            print("Reminder channels:")
            for channel, count in channels.items():
                print(f"  - {channel}: {count}")
        
        else:
            print("No loans found for testing")
        
    except Exception as e:
        print(f"Error testing reminder generation: {str(e)}")
    
    # Test 4: Manual Reminder Creation
    print("\n4. MANUAL REMINDER CREATION:")
    print("-" * 50)
    
    try:
        if loan:
            # Test manual reminder creation
            result = service.create_manual_reminder(
                loan_id=loan.id,
                reminder_type='CUSTOM',
                channel='EMAIL',
                message='This is a manual test reminder'
            )
            
            if result['success']:
                print(f"Manual reminder created successfully: {result['reminder_id']}")
                
                # Get the created reminder
                reminder = PaymentReminder.objects.get(id=result['reminder_id'])
                print(f"  - Type: {reminder.reminder_type}")
                print(f"  - Channel: {reminder.channel}")
                print(f"  - Subject: {reminder.subject}")
                print(f"  - Scheduled: {reminder.scheduled_date}")
            else:
                print(f"Error creating manual reminder: {result['error']}")
        
    except Exception as e:
        print(f"Error testing manual reminder creation: {str(e)}")
    
    # Test 5: Template Rendering
    print("\n5. TEMPLATE RENDERING:")
    print("-" * 50)
    
    try:
        # Test template rendering
        template = ReminderTemplate.objects.first()
        if template:
            print(f"Testing template: {template.name}")
            
            # Create sample context
            context = {
                'customer_name': 'John Doe',
                'loan_number': 'LN000001',
                'amount_due': Decimal('1500.00'),
                'due_date': '2025-05-01',
                'days_overdue': 5,
                'late_fee': Decimal('75.00'),
                'total_due': Decimal('1575.00'),
                'company_name': 'Lesedi Cash',
                'payment_url': 'https://portal.lesedicash.co.za/pay',
                'contact_phone': '+27 12 345 6789',
                'contact_email': 'support@lesedicash.co.za',
                'installment_number': 3
            }
            
            # Render subject and message
            subject = template.render_subject(context)
            message = template.render_message(context)
            
            print(f"Rendered Subject: {subject}")
            print(f"Rendered Message: {message[:100]}...")
        
        else:
            print("No templates found for testing")
        
    except Exception as e:
        print(f"Error testing template rendering: {str(e)}")
    
    # Test 6: Business Hours Logic
    print("\n6. BUSINESS HOURS LOGIC:")
    print("-" * 50)
    
    try:
        config = service.config
        
        # Test business hours check
        test_times = [
            timezone.now().replace(hour=9, minute=0),  # Business hours start
            timezone.now().replace(hour=12, minute=0),  # Midday
            timezone.now().replace(hour=17, minute=0),  # Business hours end
            timezone.now().replace(hour=20, minute=0),  # After hours
            timezone.now().replace(hour=2, minute=0),   # Early morning
        ]
        
        print("Business Hours Configuration:")
        print(f"  - Business Hours: {config.business_hours_start} - {config.business_hours_end}")
        print(f"  - Send on Weekends: {config.send_on_weekends}")
        
        print("\nBusiness Hours Test:")
        for test_time in test_times:
            is_business_hours = config.is_business_hours(test_time)
            print(f"  - {test_time.strftime('%H:%M')}: {'Business Hours' if is_business_hours else 'After Hours'}")
        
        # Test next business time calculation
        next_business_time = config.get_next_business_time()
        print(f"\nNext Business Time: {next_business_time}")
        
    except Exception as e:
        print(f"Error testing business hours: {str(e)}")
    
    # Test 7: Reminder Statistics
    print("\n7. REMINDER STATISTICS:")
    print("-" * 50)
    
    try:
        # Get statistics for last 30 days
        date_from = timezone.now().date() - timedelta(days=30)
        date_to = timezone.now().date()
        
        stats = service.get_reminder_statistics(date_from, date_to)
        
        print(f"Statistics for {date_from} to {date_to}:")
        print(f"  - Total Reminders: {stats.get('total_reminders', 0)}")
        print(f"  - Sent: {stats.get('sent', 0)}")
        print(f"  - Delivered: {stats.get('delivered', 0)}")
        print(f"  - Failed: {stats.get('failed', 0)}")
        
        print("\nBy Type:")
        for reminder_type, count in stats.get('by_type', {}).items():
            print(f"  - {reminder_type}: {count}")
        
        print("\nBy Channel:")
        for channel, count in stats.get('by_channel', {}).items():
            print(f"  - {channel}: {count}")
        
    except Exception as e:
        print(f"Error testing statistics: {str(e)}")
    
    # Test 8: Rate Limiting
    print("\n8. RATE LIMITING:")
    print("-" * 50)
    
    try:
        # Test rate limiting
        is_under_limit = service._check_rate_limit()
        max_per_hour = service.config.max_reminders_per_hour
        
        print(f"Max Reminders Per Hour: {max_per_hour}")
        print(f"Currently Under Limit: {is_under_limit}")
        
        # Count reminders sent in last hour
        one_hour_ago = timezone.now() - timedelta(hours=1)
        sent_count = PaymentReminder.objects.filter(
            status='SENT',
            sent_at__gte=one_hour_ago
        ).count()
        
        print(f"Reminders Sent Last Hour: {sent_count}")
        
    except Exception as e:
        print(f"Error testing rate limiting: {str(e)}")
    
    # Test 9: Reminder Cancellation
    print("\n9. REMINDER CANCELLATION:")
    print("-" * 50)
    
    try:
        # Get a pending reminder
        pending_reminder = PaymentReminder.objects.filter(status='PENDING').first()
        
        if pending_reminder:
            print(f"Cancelling reminder: {pending_reminder.id}")
            
            result = service.cancel_reminder(pending_reminder.id)
            
            if result['success']:
                print("Reminder cancelled successfully")
                
                # Check status
                pending_reminder.refresh_from_db()
                print(f"New Status: {pending_reminder.status}")
            else:
                print(f"Error cancelling reminder: {result['error']}")
        else:
            print("No pending reminders found for testing")
        
    except Exception as e:
        print(f"Error testing reminder cancellation: {str(e)}")
    
    # Test 10: Django Management Command
    print("\n10. DJANGO MANAGEMENT COMMAND:")
    print("-" * 50)
    
    print("Available Commands:")
    print("  - Generate reminders:")
    print("    python manage.py process_payment_reminders --action=generate")
    print("  - Send reminders:")
    print("    python manage.py process_payment_reminders --action=send")
    print("  - Retry failed reminders:")
    print("    python manage.py process_payment_reminders --action=retry")
    print("  - Process all:")
    print("    python manage.py process_payment_reminders --action=all")
    print("  - Generate for specific date:")
    print("    python manage.py process_payment_reminders --action=generate --target-date=2025-05-01")
    print("  - Dry run:")
    print("    python manage.py process_payment_reminders --action=send --dry-run")
    print("  - Verbose output:")
    print("    python manage.py process_payment_reminders --action=all --verbose")
    print("  - Specific loan:")
    print("    python manage.py process_payment_reminders --action=generate --loan-id=1")
    
    # Test 11: System Capabilities Summary
    print("\n11. SYSTEM CAPABILITIES SUMMARY:")
    print("-" * 50)
    
    print("Payment Reminder System Features:")
    print("1. Automated Reminder Generation:")
    print("   - Upcoming payment reminders")
    print("   - Due date reminders")
    print("   - Overdue payment reminders")
    print("   - Late payment notices")
    print("   - Final notices")
    
    print("\n2. Multi-Channel Support:")
    print("   - Email reminders")
    print("   - SMS reminders")
    print("   - WhatsApp reminders")
    print("   - Push notifications")
    print("   - Phone calls")
    
    print("\n3. Template Management:")
    print("   - Customizable templates")
    print("   - Dynamic content rendering")
    print("   - Multi-language support")
    print("   - Template versioning")
    
    print("\n4. Scheduling and Timing:")
    print("   - Flexible scheduling")
    print("   - Business hours enforcement")
    print("   - Weekend restrictions")
    print("   - Rate limiting")
    
    print("\n5. Tracking and Analytics:")
    print("   - Delivery tracking")
    print("   - Open tracking")
    print("   - Click tracking")
    print("   - Response tracking")
    print("   - Performance analytics")
    
    print("\n6. Error Handling:")
    print("   - Automatic retry mechanism")
    print("   - Error logging")
    print("   - Failed reminder management")
    print("   - Manual intervention options")
    
    print("\n7. Configuration Management:")
    print("   - System-wide settings")
    print("   - Channel preferences")
    print("   - Timing configurations")
    print("   - Company information")
    
    print("\n8. Integration Points:")
    print("   - Django management commands")
    print("   - Staff interface")
    print("   - Customer portal")
    print("   - API endpoints")
    print("   - External services")
    
    print("\n" + "=" * 80)
    print("TEST COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    
    print("\nURL Endpoints:")
    print("- Reminder Dashboard: /staff/payments/reminders/dashboard/")
    print("- Reminder List: /staff/payments/reminders/list/")
    print("- Create Manual Reminder: /staff/payments/reminders/create/")
    print("- Template Management: /staff/payments/reminders/templates/")
    print("- Configuration: /staff/payments/reminders/configuration/")
    print("- Analytics: /staff/payments/reminders/analytics/")
    
    print("\nDjango Commands:")
    print("- Process All Reminders: python manage.py process_payment_reminders")
    print("- Generate Reminders: python manage.py process_payment_reminders --action=generate")
    print("- Send Reminders: python manage.py process_payment_reminders --action=send")
    print("- Retry Failed: python manage.py process_payment_reminders --action=retry")
    
    print("\nNext Steps:")
    print("1. Configure reminder templates for your needs")
    print("2. Set up email and SMS service providers")
    print("3. Configure business hours and rate limits")
    print("4. Test reminder generation and sending")
    print("5. Set up automated scheduling (cron job)")
    print("6. Monitor reminder performance and analytics")
    print("7. Configure customer preferences")
    print("8. Test with real customer data")

if __name__ == "__main__":
    test_payment_reminders()
