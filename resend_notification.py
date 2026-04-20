import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.notification_service import NotificationService

def resend_approval_notification():
    """Resend approval notification for the most recently approved application"""
    try:
        # Find the most recently approved application
        application = OnlineLoanApplication.objects.filter(
            loan_approval='Approved'
        ).order_by('-created_at').first()

        if not application:
            print("No approved applications found.")
            return

        print(f"Found application #{application.id}")
        print(f"Customer: {application.first_name} {application.last_name}")
        print(f"Email: {application.emailaddress}")
        print(f"Phone: {application.cellphone_number}")
        print(f"Loan Amount: R{application.required_loan:,.2f}")

        # Create notification service and send notifications
        notification_service = NotificationService(application)
        success, message = notification_service.send_approval_notification()

        if success:
            print(f"\n✓ Approval notifications sent successfully!")
            print(f"Message: {message}")
        else:
            print(f"\n✗ Failed to send approval notifications")
            print(f"Error: {message}")

    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    resend_approval_notification()
