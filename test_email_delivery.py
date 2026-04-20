import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from django.core.mail import send_mail
from django.conf import settings

def test_email():
    """Test email delivery"""
    try:
        print("Email Configuration:")
        print(f"  EMAIL_BACKEND: {settings.EMAIL_BACKEND}")
        print(f"  EMAIL_HOST: {settings.EMAIL_HOST}")
        print(f"  EMAIL_PORT: {settings.EMAIL_PORT}")
        print(f"  EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}")
        print(f"  EMAIL_HOST_USER: {settings.EMAIL_HOST_USER}")
        print(f"  DEFAULT_FROM_EMAIL: {settings.DEFAULT_FROM_EMAIL}")

        print("\nSending test email...")

        subject = "Test Email from Lesedi Cash"
        message = "This is a test email to verify email delivery is working."
        recipient = "msizi@mobi-cafe.coza"

        result = send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False
        )

        if result == 1:
            print(f"✓ Email sent successfully to {recipient}")
        else:
            print(f"✗ Email failed to send. Result: {result}")

    except Exception as e:
        print(f"✗ Error sending email: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_email()
