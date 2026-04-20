from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.urls import reverse


def send_loan_application_email(application):
    """
    Send email notifications for loan application submission
    - Sends confirmation email to applicant
    - Sends notification email to staff
    """
    
    # Send confirmation email to applicant
    if application.emailaddress:
        try:
            subject = 'Your Lesedi Cash Loan Application Has Been Received'
            
            context = {
                'application': application,
                'full_name': f"{application.first_name} {application.last_name}",
                'application_number': application.account_number,
                'loan_amount': application.required_loan,
                'loan_period': application.Loan_period,
                'status_url': f"{settings.SITE_URL}/loans/status/{application.account_number}/" if hasattr(settings, 'SITE_URL') else ""
            }
            
            html_message = render_to_string('emails/loan_application_confirmation.html', context)
            text_message = render_to_string('emails/loan_application_confirmation.txt', context)
            
            send_mail(
                subject=subject,
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@lesedicash.co.za',
                recipient_list=[application.emailaddress],
                html_message=html_message,
                fail_silently=False
            )
            
        except Exception as e:
            print(f"Failed to send applicant email: {str(e)}")
    
    # Send notification email to staff
    try:
        subject = f'New Loan Application - {application.account_number}'
        
        context = {
            'application': application,
            'full_name': f"{application.first_name} {application.last_name}",
            'application_number': application.account_number,
            'loan_amount': application.required_loan,
            'loan_period': application.Loan_period,
            'review_url': f"{settings.SITE_URL}/admin/loans/onlineloanapplication/{application.id}/change/" if hasattr(settings, 'SITE_URL') else ""
        }
        
        html_message = render_to_string('emails/loan_application_staff_notification.html', context)
        text_message = render_to_string('emails/loan_application_staff_notification.txt', context)
        
        # Send to staff members - you can configure multiple recipients
        staff_emails = [
            'admin@lesedicash.co.za',
            'loans@lesedicash.co.za',
            # Add more staff emails as needed
        ]
        
        send_mail(
            subject=subject,
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@lesedicash.co.za',
            recipient_list=staff_emails,
            html_message=html_message,
            fail_silently=False
        )
        
    except Exception as e:
        print(f"Failed to send staff notification email: {str(e)}")


def send_loan_status_update_email(application, old_status, new_status):
    """
    Send email notification when loan status changes
    """
    
    if application.emailaddress:
        try:
            subject = f'Your Lesedi Cash Loan Application Status Update - {application.account_number}'
            
            context = {
                'application': application,
                'full_name': f"{application.first_name} {application.last_name}",
                'application_number': application.account_number,
                'old_status': old_status,
                'new_status': new_status,
                'status_url': f"{settings.SITE_URL}/loans/status/{application.account_number}/" if hasattr(settings, 'SITE_URL') else ""
            }
            
            html_message = render_to_string('emails/loan_status_update.html', context)
            text_message = render_to_string('emails/loan_status_update.txt', context)
            
            send_mail(
                subject=subject,
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@lesedicash.co.za',
                recipient_list=[application.emailaddress],
                html_message=html_message,
                fail_silently=False
            )
            
        except Exception as e:
            print(f"Failed to send status update email: {str(e)}")


def send_document_upload_notification(application, document_type):
    """
    Send notification when documents are uploaded
    """
    
    try:
        subject = f'Documents Uploaded - {application.account_number}'
        
        context = {
            'application': application,
            'full_name': f"{application.first_name} {application.last_name}",
            'application_number': application.account_number,
            'document_type': document_type,
            'review_url': f"{settings.SITE_URL}/admin/loans/onlineloanapplication/{application.id}/change/" if hasattr(settings, 'SITE_URL') else ""
        }
        
        html_message = render_to_string('emails/document_upload_notification.html', context)
        text_message = render_to_string('emails/document_upload_notification.txt', context)
        
        staff_emails = [
            'admin@lesedicash.co.za',
            'loans@lesedicash.co.za',
        ]
        
        send_mail(
            subject=subject,
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@lesedicash.co.za',
            recipient_list=staff_emails,
            html_message=html_message,
            fail_silently=False
        )
        
    except Exception as e:
        print(f"Failed to send document upload notification: {str(e)}")
