import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from apps.loans.models_extended import OnlineLoanApplication

def check_application():
    """Check application #4 for phone number and email"""
    try:
        application = OnlineLoanApplication.objects.get(id=4)

        print(f"Application #{application.id}")
        print(f"Customer: {application.first_name} {application.last_name}")
        print(f"Email: {application.emailaddress}")
        print(f"Phone: {application.cellphone_number}")

        # Update email to the configured Gmail account
        print(f"\nUpdating email to mavundlamsizi@gmail.com for testing...")
        application.emailaddress = 'mavundlamsizi@gmail.com'
        application.save()
        print(f"Updated email to: {application.emailaddress}")

    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    check_application()
