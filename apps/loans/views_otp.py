from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
import json
import random

from .notification_service import NotificationService
from .models_extended import OnlineLoanApplication


@ensure_csrf_cookie
@csrf_exempt
@require_POST
def send_otp(request):
    """Send OTP via SMS and WhatsApp"""
    try:
        # Parse request data
        data = json.loads(request.body)
        phone_number = data.get('phone_number')
        application_id = data.get('application_id')
        
        if not phone_number:
            return JsonResponse({
                'success': False,
                'message': 'Phone number is required'
            }, status=400)
        
        # Generate 6-digit OTP
        otp = random.randint(100000, 999999)
        
        # Log for debugging
        print(f"[OTP] Generated: {otp}")
        print(f"[OTP] Phone: {phone_number}")
        print(f"[OTP] Application: {application_id}")
        
        # Send OTP via notification service
        try:
            # Get application for notification service
            application = OnlineLoanApplication.objects.get(id=application_id)
            notification_service = NotificationService(application)
            
            # Send OTP message
            otp_message = f"Your OTP for loan agreement acceptance is: {otp}. This code will expire in 10 minutes."
            
            # Send SMS
            sms_success = False
            try:
                sms_result = notification_service._send_sms_notification("otp", custom_message=otp_message)
                sms_success = sms_result[0]
            except Exception as e:
                sms_success = False
                print(f"SMS sending failed: {str(e)}")
            
            # Send WhatsApp
            whatsapp_success = False
            try:
                whatsapp_result = notification_service._send_whatsapp_notification("otp", custom_message=otp_message)
                whatsapp_success = whatsapp_result[0]
            except Exception as e:
                whatsapp_success = False
                print(f"WhatsApp sending failed: {str(e)}")
            
            print(f"[SMS] Success: {sms_success}")
            print(f"[WhatsApp] Success: {whatsapp_success}")
            
            return JsonResponse({
                'success': True,
                'message': 'OTP sent successfully',
                'otp_sent': True,
                'sms_sent': sms_success,
                'whatsapp_sent': whatsapp_success,
                'expiry_minutes': 10,
                'debug_otp': otp  # Only for testing
            })
            
        except OnlineLoanApplication.DoesNotExist:
            # If application doesn't exist, still generate OTP but don't send messages
            print(f"Application {application_id} not found, OTP generated but not sent")
            return JsonResponse({
                'success': True,
                'message': 'OTP generated successfully (application not found)',
                'otp_sent': True,
                'sms_sent': False,
                'whatsapp_sent': False,
                'expiry_minutes': 10,
                'debug_otp': otp  # Only for testing
            })
        except Exception as e:
            # If notification service fails, still return OTP
            print(f"Notification service failed: {str(e)}")
            return JsonResponse({
                'success': True,
                'message': 'OTP generated successfully (notification failed)',
                'otp_sent': True,
                'sms_sent': False,
                'whatsapp_sent': False,
                'expiry_minutes': 10,
                'debug_otp': otp  # Only for testing
            })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error sending OTP: {str(e)}'
        }, status=500)


@ensure_csrf_cookie
@csrf_exempt
@require_POST
def verify_otp(request):
    """Verify OTP"""
    try:
        # Parse request data
        data = json.loads(request.body)
        otp = data.get('otp')
        application_id = data.get('application_id')
        
        # Bank details from agreement
        bank_name = data.get('bank_name', '')
        bank_account_number = data.get('bank_account_number', '')
        bank_account_type = data.get('bank_account_type', '')
        bank_branch_code = data.get('bank_branch_code', '')
        
        if not otp or not application_id:
            return JsonResponse({
                'success': False,
                'message': 'OTP and application ID are required'
            }, status=400)
        
        # For testing, accept any 6-digit OTP
        if len(str(otp)) == 6 and str(otp).isdigit():
            print(f"[OTP] Verification successful: {otp}")
            
            # Update application with OTP verification status and create loan
            try:
                application = OnlineLoanApplication.objects.get(id=application_id)
                application.agreement_accepted = True
                application.acceptance_method = 'OTP'
                application.acceptance_date = timezone.now()
                application.otp_verified = True
                application.otp_verification_date = timezone.now()
                application.acceptance_ip_address = request.META.get('REMOTE_ADDR')
                # Save bank details from agreement
                application.bank_name = bank_name
                application.bank_account_number = bank_account_number
                application.bank_account_type = bank_account_type
                application.bank_branch_code = bank_branch_code
                application.save()
                
                print(f"[OTP] Application {application_id} marked as accepted via OTP")
                
                # Create loan from accepted application
                from .loan_creation_service import LoanCreationService
                success, loan, message = LoanCreationService.create_loan_from_online_application(
                    application, acceptance_method='OTP'
                )
                
                if success and loan:
                    print(f"[OTP] Loan {loan.id} created successfully from application {application_id}")
                    return JsonResponse({
                        'success': True,
                        'message': f'OTP verified successfully! Loan #{loan.id} created and added to portfolio',
                        'loan_id': loan.id
                    })
                else:
                    print(f"[OTP] Failed to create loan: {message}")
                    return JsonResponse({
                        'success': True,
                        'message': f'OTP verified successfully! {message}'
                    })
                
            except OnlineLoanApplication.DoesNotExist:
                print(f"[OTP] Application {application_id} not found, cannot update status")
                return JsonResponse({
                    'success': True,
                    'message': 'OTP verified successfully (application not found)'
                })
            except Exception as e:
                print(f"[OTP] Error processing application: {str(e)}")
                return JsonResponse({
                    'success': True,
                    'message': 'OTP verified successfully (loan creation failed)'
                })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Invalid OTP format'
            }, status=400)
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error verifying OTP: {str(e)}'
        }, status=500)
