from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from twilio.rest import Client
import logging

logger = logging.getLogger(__name__)

def send_quotation_email(application, quotation_data):
    """Send quotation email to borrower"""
    try:
        subject = f"Pre-Agreement Statement and Quotation - Application #{application.id}"
        
        context = {
            'application': application,
            'quotation_data': quotation_data,
            'site_url': settings.SITE_URL,
        }
        
        html_message = render_to_string('loans/email/quotation_email.html', context)
        text_message = render_to_string('loans/email/quotation_email.txt', context)
        
        send_mail(
            subject=subject,
            message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[application.emailaddress],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Quotation email sent to {application.emailaddress} for application #{application.id}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send quotation email: {str(e)}")
        return False

def send_quotation_whatsapp(application, quotation_data):
    """Send quotation WhatsApp message to borrower"""
    try:
        if not settings.TWILIO_WHATSAPP_ENABLED:
            logger.warning("WhatsApp is not enabled")
            return False
            
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        
        message = f"""Lesedi Cash: Your Pre-Agreement Statement and Quotation (#{application.id}) is ready.
        
Loan Amount: R{application.required_loan:,.2f}
Term: {application.Loan_period} months
Monthly Installment: R{quotation_data['monthly_installment']:,.2f}

View full terms: {settings.SITE_URL}/staff/loans/quotation/{application.id}/
Valid until: {quotation_data['valid_until']}

Reply ACCEPT to proceed or call +27 11 234 5678"""
        
        from_whatsapp_number = f"whatsapp:{settings.TWILIO_BUSINESS_WHATSAPP_NUMBER}"
        to_whatsapp_number = f"whatsapp:{application.cellphone_number}"
        
        message = client.messages.create(
            body=message,
            from_=from_whatsapp_number,
            to=to_whatsapp_number
        )
        
        logger.info(f"WhatsApp sent to {application.cellphone_number} for application #{application.id}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send WhatsApp: {str(e)}")
        return False

def send_agreement_notification(application, acceptance_method):
    """Send agreement acceptance notification"""
    try:
        subject = f"Loan Agreement Accepted - Application #{application.id}"
        
        context = {
            'application': application,
            'acceptance_method': acceptance_method,
            'site_url': settings.SITE_URL,
        }
        
        html_message = render_to_string('loans/email/agreement_accepted.html', context)
        text_message = render_to_string('loans/email/agreement_accepted.txt', context)
        
        # Send email to borrower
        send_mail(
            subject=subject,
            message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[application.emailaddress],
            html_message=html_message,
            fail_silently=False,
        )
        
        # Send notification to lender
        lender_html = render_to_string('loans/email/lender_notification.html', context)
        send_mail(
            subject=f"New Loan Agreement Accepted - #{application.id}",
            message=lender_html,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=['support@lesedicash.co.za'],
            html_message=lender_html,
            fail_silently=False,
        )
        
        # Send WhatsApp if enabled
        if settings.TWILIO_WHATSAPP_ENABLED:
            send_agreement_whatsapp(application, acceptance_method)
            
        logger.info(f"Agreement acceptance notification sent for application #{application.id}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send agreement notification: {str(e)}")
        return False

def resend_quotation_email(application):
    """Resend quotation email to borrower"""
    try:
        subject = f"RESUBMITTED: Pre-Agreement Statement and Quotation - Application #{application.id}"
        
        context = {
            'application': application,
            'site_url': settings.SITE_URL,
            'resend_date': datetime.now().strftime("%B %d, %Y at %H:%M"),
        }
        
        html_message = render_to_string('loans/email/quotation_resend.html', context)
        text_message = render_to_string('loans/email/quotation_resend.txt', context)
        
        send_mail(
            subject=subject,
            message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[application.emailaddress],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Quotation email resent to {application.emailaddress} for application #{application.id}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to resend quotation email: {str(e)}")
        return False

def send_agreement_whatsapp(application, acceptance_method):
    """Send agreement acceptance WhatsApp message"""
    try:
        if not settings.TWILIO_WHATSAPP_ENABLED:
            return False
            
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        
        method_text = {
            'signature': 'electronic signature',
            'otp': 'OTP verification',
            'telephonic': 'telephonic acceptance'
        }.get(acceptance_method, 'electronic acceptance')
        
        message = f"""✅ LOAN AGREEMENT ACCEPTED

Application #{application.id}
Amount: R{application.required_loan:,.2f}
Method: {method_text}

Your loan agreement is now legally binding.
First payment due: 1st of next month.

Thank you for choosing Lesedi Cash!"""
        
        from_whatsapp_number = f"whatsapp:{settings.TWILIO_BUSINESS_WHATSAPP_NUMBER}"
        to_whatsapp_number = f"whatsapp:{application.cellphone_number}"
        
        message = client.messages.create(
            body=message,
            from_=from_whatsapp_number,
            to=to_whatsapp_number
        )
        
        logger.info(f"Agreement WhatsApp sent to {application.cellphone_number} for application #{application.id}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send agreement WhatsApp: {str(e)}")
        return False
