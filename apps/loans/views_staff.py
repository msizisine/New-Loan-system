from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Count, Sum
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import LoanApplication, Loan, LoanProduct
from .models_extended import OnlineLoanApplication
from .document_verification import DocumentVerificationService
from .notification_service import NotificationService
from apps.customers.models import Customer


def is_staff_user(user):
    """Check if user is staff or admin"""
    return user.is_staff or user.is_superuser


def is_superuser(user):
    """Check if user is superuser"""
    return user.is_superuser


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def staff_dashboard(request):
    """Staff dashboard showing pending applications and loan statistics"""
    
    # Get pending applications
    pending_applications = OnlineLoanApplication.objects.filter(
        loan_approval='Pending'
    ).order_by('-created_at')
    
    # Get applications under review
    under_review_applications = OnlineLoanApplication.objects.filter(
        loan_approval='Under Review'
    ).order_by('-created_at')
    
    # Get recent approved applications
    recent_approved = OnlineLoanApplication.objects.filter(
        loan_approval='Approved'
    ).order_by('-created_at')[:10]
    
    # Get statistics
    stats = {
        'total_pending': pending_applications.count(),
        'total_under_review': under_review_applications.count(),
        'total_approved_today': OnlineLoanApplication.objects.filter(
            loan_approval='Approved',
            created_at=timezone.now().date()
        ).count(),
        'total_active_loans': Loan.objects.filter(status='ACTIVE').count(),
        'total_loans_in_arrears': Loan.objects.filter(status='ARREARS').count(),
    }
    
    # Get loan portfolio summary
    portfolio_summary = Loan.objects.filter(
        status__in=['ACTIVE', 'ARREARS']
    ).aggregate(
        total_disbursed=Sum('amount_disbursed'),
        total_outstanding=Sum('balance_outstanding'),
        total_loans=Count('id')
    )
    
    context = {
        'pending_applications': pending_applications,
        'under_review_applications': under_review_applications,
        'recent_approved': recent_approved,
        'stats': stats,
        'portfolio_summary': portfolio_summary,
        'title': 'Staff Dashboard'
    }
    
    return render(request, 'loans/staff_dashboard.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def application_detail(request, application_id):
    """Detailed view of a loan application"""
    application = get_object_or_404(
        OnlineLoanApplication,
        id=application_id
    )
    
    # Run document verification
    verification_service = DocumentVerificationService(application)
    verification_results = verification_service.run_full_verification()
    
    # Try to find associated customer and loan history
    customer_loans = []
    try:
        from apps.customers.models import Customer
        customer = Customer.objects.filter(
            first_name=application.first_name,
            last_name=application.last_name
        ).first()
        
        if customer:
            customer_loans = Loan.objects.filter(customer=customer).order_by('-created_at')
    except:
        pass
    
    context = {
        'application': application,
        'customer_loans': customer_loans,
        'verification_results': verification_results,
        'title': f'Application #{application.id}',
        'user': request.user,
        'is_superuser': request.user.is_superuser
    }
    
    return render(request, 'loans/application_detail.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def application_list(request):
    """List all loan applications with filtering and search"""
    
    # Filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    
    applications = OnlineLoanApplication.objects.all().order_by('-created_at')
    
    if status_filter:
        applications = applications.filter(loan_approval=status_filter)
    
    if search_query:
        applications = applications.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(id_number__icontains=search_query) |
            Q(account_number__icontains=search_query)
        )
    
    # Application statistics
    app_stats = OnlineLoanApplication.objects.values('loan_approval').annotate(count=Count('id'))
    
    context = {
        'applications': applications,
        'app_stats': dict((item['loan_approval'], item['count']) for item in app_stats),
        'status_filter': status_filter,
        'search_query': search_query,
        'title': 'All Applications'
    }
    
    return render(request, 'loans/application_list.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
@require_POST
def approve_application(request, application_id):
    """Approve a loan application with NCR compliance validation"""
    application = get_object_or_404(OnlineLoanApplication, id=application_id)
    
    # Get approval parameters from form
    approved_amount = request.POST.get('approved_amount')
    approved_term = request.POST.get('approved_term_months')
    approved_rate = request.POST.get('approved_interest_rate')
    
    # Validate input parameters
    try:
        approved_amount = float(approved_amount)
        approved_term = int(approved_term)
        approved_rate = float(approved_rate)
    except (ValueError, TypeError):
        messages.error(request, 'Invalid approval parameters provided.')
        return redirect('loans_staff:application_detail', application_id=application_id)
    
    # NCR compliance validation
    from .ncr_utils import NCRCompliance
    
    # Validate interest rate using new NCR guidelines
    rate_validation = NCRCompliance.validate_interest_rate(
        approved_rate, 
        approved_term,
        loan_type='unsecured_credit'  # Default loan type
    )
    
    if not rate_validation['is_valid']:
        max_annual = rate_validation.get('max_allowed_annual_rate', approved_rate * 12)
        messages.error(
            request, 
            f'Interest rate of {approved_rate}% per month ({approved_rate * 12:.2f}% per annum) exceeds NCR maximum of {rate_validation["max_allowed_rate"]}% per month ({max_annual:.2f}% per annum) for {rate_validation["loan_type"]} loans.'
        )
        return redirect('loans_staff:application_detail', application_id=application_id)
    
    # Check affordability if income data is available
    if application.net_pay and hasattr(application, 'total_expenses'):
        from decimal import Decimal
        affordability_check = NCRCompliance.check_affordability(
            Decimal(str(application.net_pay)),
            Decimal(str(application.total_expenses)),
            NCRCompliance.calculate_monthly_installment(Decimal(str(approved_amount)), Decimal(str(approved_rate)), approved_term)
        )
        
        if not affordability_check['is_affordable']:
            messages.warning(
                request,
                'Loan may not meet NCR affordability guidelines. Please review carefully.'
            )
    
    # Update application status and details
    try:
        application.loan_approval = 'Approved'
        application.required_loan = approved_amount
        application.Loan_period = approved_term
        # You might want to add fields to store the approved rate
        # application.approved_interest_rate = approved_rate
        application.save()
        
        # Generate loan summary for logging using updated NCR guidelines
        loan_summary = NCRCompliance.generate_loan_summary(
            Decimal(str(approved_amount)), 
            Decimal(str(approved_rate)), 
            approved_term,
            Decimal(str(application.net_pay)) if application.net_pay else None,
            Decimal(str(getattr(application, 'total_expenses', None))) if getattr(application, 'total_expenses', None) else None,
            loan_type='unsecured_credit'  # Default loan type
        )
        
        # Log the approval details for audit purposes
        print(f"Loan Approved - Application #{application.id}:")
        print(f"  Amount: R{approved_amount}")
        print(f"  Term: {approved_term} months")
        print(f"  Rate: {approved_rate}% per month")
        print(f"  Monthly Installment: R{loan_summary['monthly_installment']}")
        print(f"  NCR Compliant: {loan_summary['ncr_compliant']}")
        print(f"  Approved by: {request.user.username}")
        
        # Send notifications
        notification_service = NotificationService(application)
        success, message = notification_service.send_approval_notification()
        
        if success:
            messages.success(
                request, 
                f'Application #{application.id} approved successfully! '
                f'Loan amount: R{approved_amount:.2f}, '
                f'Term: {approved_term} months, '
                f'Rate: {approved_rate}% per month. '
                f'Notifications sent to applicant.'
            )
        else:
            messages.warning(
                request, 
                f'Application approved but notification failed: {message}'
            )
        
        return redirect('loans_staff:application_detail', application_id=application_id)
        
    except Exception as e:
        messages.error(request, f'Error approving application: {str(e)}')
        return redirect('loans_staff:application_detail', application_id=application_id)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
@require_POST
def reject_application(request, application_id):
    """Reject a loan application"""
    application = get_object_or_404(OnlineLoanApplication, id=application_id)
    
    # Get rejection reason from form
    reason = request.POST.get('rejection_reason', 'Application does not meet our current lending criteria')
    
    application.loan_approval = 'Rejected'
    application.save()
    
    # Send notifications
    notification_service = NotificationService(application)
    success, message = notification_service.send_rejection_notification(reason)
    
    if success:
        messages.success(request, f'Application #{application.id} rejected and notifications sent!')
    else:
        messages.warning(request, f'Application rejected but notification failed: {message}')
    
    return redirect('loans_staff:application_list')


def loan_agreement(request, application_id):
    """Generate and display loan agreement"""
    application = get_object_or_404(OnlineLoanApplication, id=application_id)
    
    # Check if agreement has already been accepted
    if application.agreement_accepted:
        # Redirect to agreement accepted page
        return redirect('loans_staff:agreement_accepted', application_id=application_id)
    
    context = {
        'application': application,
        'title': f'Loan Agreement - Application #{application.id}'
    }
    
    return render(request, 'loans/loan_agreement.html', context)


def agreement_accepted(request, application_id):
    """Show agreement already accepted page"""
    application = get_object_or_404(OnlineLoanApplication, id=application_id)
    
    # Get loan details if available
    loan = None
    if hasattr(application, 'loanapplication_set') and application.loanapplication_set.exists():
        loan_app = application.loanapplication_set.first()
        if hasattr(loan_app, 'loan'):
            loan = loan_app.loan
    
    context = {
        'application': application,
        'loan': loan,
        'title': f'Agreement Already Accepted - Application #{application.id}'
    }
    
    return render(request, 'loans/agreement_accepted.html', context)


def loan_quotation(request, application_id):
    """Generate and display loan quotation"""
    from .simple_calculation import calculate_monthly_installment
    from .notifications import send_quotation_email, send_quotation_whatsapp
    from datetime import datetime, timedelta
    
    application = get_object_or_404(OnlineLoanApplication, id=application_id)
    
    # Calculate monthly installment using simple function
    monthly_installment = calculate_monthly_installment(
        application.required_loan or 0,
        25,  # 25% annual rate
        application.Loan_period or 12
    )
    
    # Calculate quotation data
    valid_until = datetime.now() + timedelta(days=30)
    
    quotation_data = {
        'monthly_installment': monthly_installment,
        'valid_until': valid_until.strftime("%B %d, %Y")
    }
    
    # Handle form submission for sending notifications
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'send_email':
            success = send_quotation_email(application, quotation_data)
            if success:
                messages.success(request, 'Quotation email sent successfully!')
            else:
                messages.error(request, 'Failed to send quotation email. Please try again.')
                
        elif action == 'send_whatsapp':
            success = send_quotation_whatsapp(application, quotation_data)
            if success:
                messages.success(request, 'Quotation sent via WhatsApp successfully!')
            else:
                messages.error(request, 'Failed to send WhatsApp. Please try again.')
                
        elif action == 'resend_email':
            success = resend_quotation_email(application)
            if success:
                messages.success(request, 'Quotation email resent successfully!')
            else:
                messages.error(request, 'Failed to resend quotation email. Please try again.')
    
    context = {
        'application': application,
        'title': f'Pre-Agreement Statement and Quotation - Application #{application.id}',
        'monthly_installment': monthly_installment,
        'quotation_data': quotation_data
    }
    
    return render(request, 'loans/loan_quotation.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
@require_POST
def mark_under_review(request, application_id):
    """Mark application as under review"""
    application = get_object_or_404(OnlineLoanApplication, id=application_id)
    
    application.loan_approval = 'Under Review'
    application.save()
    
    messages.success(request, f'Application #{application.id} marked as under review.')
    return redirect('loans_staff:application_detail', application_id=application.id)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
@require_POST
def run_verification(request, application_id):
    """Run document verification for an application"""
    application = get_object_or_404(OnlineLoanApplication, id=application_id)
    
    try:
        verification_service = DocumentVerificationService(application)
        verification_results = verification_service.run_full_verification()
        
        # Store verification results in session or create a verification record
        request.session[f'verification_results_{application_id}'] = verification_results
        
        messages.success(request, f'Document verification completed for application #{application.id}!')
        return redirect('loans_staff:application_detail', application_id=application_id)
        
    except Exception as e:
        messages.error(request, f'Error running verification: {str(e)}')
        return redirect('loans_staff:application_detail', application_id=application.id)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def disbursements(request):
    """View all disbursements - pending on top, completed below"""
    from django.db.models import Count, Sum
    from apps.loans.models import LoanApplication
    from apps.loans.models_extended import OnlineLoanApplication

    # Get all LoanApplication where agreement is accepted and status is APPROVED
    loan_apps = LoanApplication.objects.filter(
        status='APPROVED',
        agreement_accepted=True
    ).order_by('-created_at')

    # Get all OnlineLoanApplication where agreement is accepted and loan_approval is Approved
    online_apps = OnlineLoanApplication.objects.filter(
        loan_approval='Approved',
        agreement_accepted=True
    ).order_by('-created_at')

    # Combine applications
    applications = list(loan_apps) + list(online_apps)

    # Separate into pending and completed
    pending_apps = []
    completed_apps = []

    for app in applications:
        has_disbursed_loan = False
        if hasattr(app, 'loan') and app.loan:
            if app.loan.status in ['DISBURSED', 'ACTIVE'] or app.loan.amount_disbursed > 0:
                has_disbursed_loan = True

        if not has_disbursed_loan:
            pending_apps.append(app)
        else:
            completed_apps.append(app)

    # Calculate amounts based on model type
    def get_amount(app):
        if hasattr(app, 'approved_amount'):
            return app.approved_amount or 0
        elif hasattr(app, 'required_loan'):
            return app.required_loan or 0
        return 0

    # Statistics
    stats = {
        'total_pending': len(pending_apps),
        'total_completed': len(completed_apps),
        'total_amount_pending': sum(get_amount(app) for app in pending_apps),
        'total_amount_completed': sum(get_amount(app) for app in completed_apps),
        'signature_method': {
            'OTP': len([a for a in pending_apps if a.acceptance_method == 'OTP']),
            'Electronic': len([a for a in pending_apps if a.acceptance_method == 'Electronic']),
            'Email': len([a for a in pending_apps if a.acceptance_method == 'Email']),
            'NONE': len([a for a in pending_apps if a.acceptance_method == 'NONE']),
        }
    }

    context = {
        'pending_applications': pending_apps,
        'completed_applications': completed_apps,
        'stats': stats,
        'title': 'Disbursements'
    }

    return render(request, 'loans/disbursements.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def process_disbursement(request, application_id):
    """Process disbursement for an application - redirect to disbursement options page"""
    from apps.loans.models import LoanApplication
    from apps.loans.models_extended import OnlineLoanApplication

    try:
        # Try to get as OnlineLoanApplication first
        try:
            application = OnlineLoanApplication.objects.get(id=application_id)
            is_online = True
        except OnlineLoanApplication.DoesNotExist:
            application = LoanApplication.objects.get(id=application_id)
            is_online = False

        # Store application ID in session for disbursement processing
        request.session['disbursement_application_id'] = application_id

        return redirect('loans_staff:disbursement_options')

    except Exception as e:
        messages.error(request, f'Error loading disbursement options: {str(e)}')
        return redirect('loans_staff:disbursements')


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def disbursement_options(request):
    """Show disbursement options page"""
    from apps.loans.models import LoanApplication
    from apps.loans.models_extended import OnlineLoanApplication
    from apps.customers.models import Customer

    application_id = request.session.get('disbursement_application_id')
    if not application_id:
        messages.error(request, 'No application selected for disbursement.')
        return redirect('loans_staff:disbursements')

    try:
        # Try to get as OnlineLoanApplication first
        try:
            application = OnlineLoanApplication.objects.get(id=application_id)
            is_online = True
        except OnlineLoanApplication.DoesNotExist:
            application = LoanApplication.objects.get(id=application_id)
            is_online = False

        # Calculate loan amount and get bank details
        if is_online:
            loan_amount = application.required_loan
            customer_name = f"{application.first_name} {application.last_name}"
            
            # Get bank details from OnlineLoanApplication (captured during agreement)
            bank_details = {
                'bank_name': application.bank_name or 'N/A',
                'account_number': application.bank_account_number or application.account_number or 'N/A',
                'account_type': application.bank_account_type or 'N/A',
                'branch_code': application.bank_branch_code or 'N/A'
            }
            
            # Fallback to Customer model if no bank details in application
            if not application.bank_name or not application.bank_account_number:
                try:
                    customer = Customer.objects.filter(
                        south_african_id=str(application.id_number)
                    ).first()
                    if not customer:
                        customer = Customer.objects.filter(
                            contact_number=application.cellphone_number
                        ).first()
                    if customer and customer.bank_name:
                        bank_details = {
                            'bank_name': customer.bank_name,
                            'account_number': customer.bank_account_number,
                            'account_type': customer.bank_account_type,
                            'branch_code': customer.bank_branch_code
                        }
                except:
                    pass
        else:
            loan_amount = application.approved_amount
            customer_name = f"{application.customer.first_name} {application.customer.last_name}"
            bank_details = {
                'bank_name': application.customer.bank_name or 'N/A',
                'account_number': application.customer.bank_account_number or 'N/A',
                'account_type': application.customer.bank_account_type or 'N/A',
                'branch_code': application.customer.bank_branch_code or 'N/A'
            }

        # Calculate initiation fee using NCR-compliant method
        from .ncr_utils import NCRComplianceCalculator
        initiation_fee = NCRComplianceCalculator.calculate_initiation_fee(Decimal(str(loan_amount)), 'unsecured_loans')
        total_amount = loan_amount + float(initiation_fee)

        context = {
            'application': application,
            'is_online': is_online,
            'loan_amount': loan_amount,
            'initiation_fee': initiation_fee,
            'customer_name': customer_name,
            'bank_details': bank_details,
            'title': 'Disbursement Options'
        }

        return render(request, 'loans/disbursement_options.html', context)

    except Exception as e:
        messages.error(request, f'Error loading disbursement options: {str(e)}')
        return redirect('loans_staff:disbursements')


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def disbursement_manual(request):
    """Manual EFT payment disbursement"""
    from apps.loans.models import LoanApplication, Loan, LoanProduct
    from apps.loans.models_extended import OnlineLoanApplication
    from apps.customers.models import Customer
    from django.utils import timezone
    from datetime import timedelta
    from decimal import Decimal

    application_id = request.session.get('disbursement_application_id')
    if not application_id:
        messages.error(request, 'No application selected for disbursement.')
        return redirect('loans_staff:disbursements')

    if request.method != 'POST':
        messages.error(request, 'Please select a disbursement option first.')
        return redirect('loans_staff:disbursement_options')

    try:
        # Get application
        try:
            application = OnlineLoanApplication.objects.get(id=application_id)
            is_online = True
        except OnlineLoanApplication.DoesNotExist:
            application = LoanApplication.objects.get(id=application_id)
            is_online = False

        # Get form data
        disbursement_amount = request.POST.get('disbursement_amount', '')
        bank_name = request.POST.get('bank_name', '')
        account_number = request.POST.get('account_number', '')
        account_type = request.POST.get('account_type', '')
        branch_code = request.POST.get('branch_code', '')
        payment_reference = request.POST.get('payment_reference', '')
        account_holder = request.POST.get('account_holder', '')
        payment_date = request.POST.get('payment_date', '')
        notes = request.POST.get('notes', '')

        # Validate required fields
        if not disbursement_amount:
            messages.error(request, 'Disbursement amount is required.')
            return redirect('loans_staff:disbursement_options')
        
        if not payment_reference:
            messages.error(request, 'Payment reference is required.')
            return redirect('loans_staff:disbursement_options')

        disbursement_amount = Decimal(disbursement_amount)

        # Create loan
        loan_product = LoanProduct.objects.first()
        if not loan_product:
            messages.error(request, 'No loan product found.')
            return redirect('loans_staff:disbursements')

        customer = None
        if is_online:
            # Try to get existing customer
            customer = Customer.objects.filter(
                south_african_id=str(application.id_number)
            ).first()
            
            if not customer:
                # Create User first
                username = f"{application.first_name.lower()}.{application.last_name.lower()}".replace(' ', '')
                counter = 1
                while User.objects.filter(username=username).exists():
                    username = f"{username}{counter}"
                    counter += 1
                
                import secrets
                password = secrets.token_urlsafe(16)
                user = User.objects.create_user(
                    username=username,
                    email=application.emailaddress or f"{username}@example.com",
                    password=password
                )
                
                # Derive date of birth from ID number (YYMMDD format)
                from datetime import date, datetime
                id_str = str(application.id_number).zfill(13)
                yy = int(id_str[0:2])
                mm = int(id_str[2:4])
                dd = int(id_str[4:6])
                current_year = datetime.now().year % 100
                century = 1900 if yy <= current_year else 2000
                birth_date = date(century + yy, mm, dd)
                
                # Map gender
                gender_map = {'Male': 'M', 'Female': 'F', 'Other': 'M'}
                gender = gender_map.get(application.gender, 'M')
                
                # Create customer with all required fields
                customer = Customer.objects.create(
                    user=user,
                    first_name=application.first_name,
                    last_name=application.last_name,
                    south_african_id=str(application.id_number),
                    gender=gender,
                    date_of_birth=birth_date,
                    contact_number=application.cellphone_number or '0000000000',
                    email_address=application.emailaddress or f"{username}@example.com",
                    physical_address=application.address_street or 'Unknown',
                    postal_address=application.address_street or 'Unknown',
                    province='Gauteng',  # Default
                    city=application.address_town or 'Unknown',
                    postal_code=str(application.address_postcode) if application.address_postcode else '0000',
                    employment_status='EMPLOYED',  # Default
                    employer_name=application.employer_name or 'Unknown',
                    occupation='Unknown',
                    monthly_income=Decimal(str(application.gross_pay)) if application.gross_pay else Decimal('0'),
                    bank_name=bank_name or 'Unknown',
                    bank_account_number=account_number or '0000000000',
                    bank_account_type=account_type or 'SAVINGS',
                    bank_branch_code=branch_code or '000000'
                )
            
            # Update bank details if customer already exists
            if bank_name:
                customer.bank_name = bank_name
            if account_number:
                customer.bank_account_number = account_number
            if account_type:
                customer.bank_account_type = account_type
            if branch_code:
                customer.bank_branch_code = branch_code
            customer.save()
            principal_amount = application.required_loan
            term_months = application.Loan_period
        else:
            customer = application.customer
            # Update bank details from form
            if bank_name:
                customer.bank_name = bank_name
            if account_number:
                customer.bank_account_number = account_number
            if account_type:
                customer.bank_account_type = account_type
            if branch_code:
                customer.bank_branch_code = branch_code
            customer.save()
            principal_amount = application.approved_amount
            term_months = int(application.approved_term_months)

        # Calculate loan details
        interest_rate = loan_product.interest_rate
        monthly_payment = loan_product.calculate_monthly_payment(principal_amount, term_months)
        total_repayment = monthly_payment * term_months
        
        # Calculate initiation fee using database configuration
        from .models_charges import ChargeConfiguration
        from .ncr_utils import NCRComplianceCalculator
        initiation_fee = NCRComplianceCalculator.calculate_initiation_fee(principal_amount, 'unsecured_loans')

        # Create loan application first (required by Loan model)
        loan_app = LoanApplication.objects.create(
            customer=customer,
            loan_product=loan_product,
            requested_amount=principal_amount,
            requested_term_months=term_months,
            purpose='Manual EFT Disbursement',
            status='APPROVED',
            approved_amount=principal_amount,
            approved_term_months=term_months,
            approved_interest_rate=interest_rate,
            reviewed_by=request.user,
            agreement_accepted=True,
            acceptance_date=timezone.now()
        )

        # Create loan with APPROVED status (will be set to ACTIVE after disbursement)
        loan = Loan.objects.create(
            loan_application=loan_app,
            customer=customer,
            loan_product=loan_product,
            principal_amount=principal_amount,
            term_months=term_months,
            interest_rate=interest_rate,
            monthly_payment=monthly_payment,
            total_repayment=total_repayment,
            initiation_fee=initiation_fee,
            balance_outstanding=principal_amount + initiation_fee,
            status='APPROVED',
            amount_disbursed=Decimal('0'),
            application_date=application.created_at,
            approval_date=timezone.now()
        )

        # Link loan to OnlineLoanApplication if applicable
        if is_online:
            application.loan = loan
            application.save()

        # Create LoanDisbursement record
        from .models import LoanDisbursement
        disbursement = LoanDisbursement.objects.create(
            loan=loan,
            disbursement_amount=disbursement_amount,
            method='EFT',
            bank_name=bank_name,
            bank_account_number=account_number,
            bank_account_type=account_type,
            bank_branch_code=branch_code,
            bank_account_holder=account_holder,
            transaction_reference=payment_reference,
            status='PENDING',
            processed_by=request.user
        )

        # Process the disbursement using ManualEFTService
        from .payment_services import ManualEFTService
        eft_service = ManualEFTService()
        result = eft_service.confirm_disbursement(
            disbursement=disbursement,
            processed_by_user=request.user,
            notes=notes
        )

        if result.get('success'):
            messages.success(request, f'Manual EFT disbursement of R {principal_amount:,.2f} processed successfully for {customer.first_name} {customer.last_name}. Reference: {payment_reference}')
        else:
            messages.error(request, f'Disbursement confirmation failed: {result.get("message", "Unknown error")}')

        del request.session['disbursement_application_id']
        return redirect('loans_staff:disbursements')

    except Exception as e:
        messages.error(request, f'Error processing manual disbursement: {str(e)}')
        return redirect('loans_staff:disbursements')


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def disbursement_integrator(request):
    """Payment integrator disbursement"""
    from apps.loans.models import LoanApplication, Loan, LoanProduct
    from apps.loans.models_extended import OnlineLoanApplication
    from apps.customers.models import Customer
    from django.utils import timezone
    from datetime import timedelta

    application_id = request.session.get('disbursement_application_id')
    if not application_id:
        messages.error(request, 'No application selected for disbursement.')
        return redirect('loans_staff:disbursements')

    if request.method != 'POST':
        messages.error(request, 'Please select a disbursement option first.')
        return redirect('loans_staff:disbursement_options')

    try:
        # Get application
        try:
            application = OnlineLoanApplication.objects.get(id=application_id)
            is_online = True
        except OnlineLoanApplication.DoesNotExist:
            application = LoanApplication.objects.get(id=application_id)
            is_online = False

        provider = request.POST.get('provider', 'OZOW')
        bank_name = request.POST.get('bank_name', '')
        account_number = request.POST.get('account_number', '')
        account_type = request.POST.get('account_type', '')
        branch_code = request.POST.get('branch_code', '')
        account_holder = request.POST.get('account_holder', '')

        # Create loan
        loan_product = LoanProduct.objects.first()
        if not loan_product:
            messages.error(request, 'No loan product found.')
            return redirect('loans_staff:disbursements')

        customer = None
        if is_online:
            # Try to get existing customer
            customer = Customer.objects.filter(
                south_african_id=str(application.id_number)
            ).first()
            
            if not customer:
                # Create User first
                username = f"{application.first_name.lower()}.{application.last_name.lower()}".replace(' ', '')
                counter = 1
                while User.objects.filter(username=username).exists():
                    username = f"{username}{counter}"
                    counter += 1
                
                import secrets
                password = secrets.token_urlsafe(16)
                user = User.objects.create_user(
                    username=username,
                    email=application.emailaddress or f"{username}@example.com",
                    password=password
                )
                
                # Derive date of birth from ID number (YYMMDD format)
                from datetime import date
                id_str = str(application.id_number).zfill(13)
                yy = int(id_str[0:2])
                mm = int(id_str[2:4])
                dd = int(id_str[4:6])
                current_year = datetime.now().year % 100
                century = 1900 if yy <= current_year else 2000
                birth_date = date(century + yy, mm, dd)
                
                # Map gender
                gender_map = {'Male': 'M', 'Female': 'F', 'Other': 'M'}
                gender = gender_map.get(application.gender, 'M')
                
                # Create customer with all required fields
                customer = Customer.objects.create(
                    user=user,
                    first_name=application.first_name,
                    last_name=application.last_name,
                    south_african_id=str(application.id_number),
                    gender=gender,
                    date_of_birth=birth_date,
                    contact_number=application.cellphone_number or '0000000000',
                    email_address=application.emailaddress or f"{username}@example.com",
                    physical_address=application.address_street or 'Unknown',
                    postal_address=application.address_street or 'Unknown',
                    province='Gauteng',  # Default
                    city=application.address_town or 'Unknown',
                    postal_code=str(application.address_postcode) if application.address_postcode else '0000',
                    employment_status='EMPLOYED',  # Default
                    employer_name=application.employer_name or 'Unknown',
                    occupation='Unknown',
                    monthly_income=Decimal(str(application.gross_pay)) if application.gross_pay else Decimal('0'),
                    bank_name=bank_name or 'Unknown',
                    bank_account_number=account_number or '0000000000',
                    bank_account_type=account_type or 'SAVINGS',
                    bank_branch_code=branch_code or '000000'
                )
            
            # Update bank details if customer already exists
            if bank_name:
                customer.bank_name = bank_name
            if account_number:
                customer.bank_account_number = account_number
            if account_type:
                customer.bank_account_type = account_type
            if branch_code:
                customer.bank_branch_code = branch_code
            customer.save()
            principal_amount = application.required_loan
            term_months = application.Loan_period
        else:
            customer = application.customer
            if bank_name:
                customer.bank_name = bank_name
            if account_number:
                customer.bank_account_number = account_number
            if account_type:
                customer.bank_account_type = account_type
            if branch_code:
                customer.bank_branch_code = branch_code
            customer.save()
            principal_amount = application.approved_amount
            term_months = int(application.approved_term_months)

        # Calculate loan details
        interest_rate = loan_product.interest_rate
        monthly_payment = loan_product.calculate_monthly_payment(principal_amount, term_months)
        total_repayment = monthly_payment * term_months
        
        # Calculate initiation fee using NCR-compliant method
        from .ncr_utils import NCRComplianceCalculator
        initiation_fee = NCRComplianceCalculator.calculate_initiation_fee(Decimal(str(principal_amount)), 'unsecured_loans')

        # Create loan
        loan = Loan.objects.create(
            customer=customer,
            loan_product=loan_product,
            principal_amount=principal_amount,
            term_months=term_months,
            interest_rate=interest_rate,
            monthly_payment=monthly_payment,
            total_repayment=total_repayment,
            initiation_fee=initiation_fee,
            balance_outstanding=principal_amount + initiation_fee,
            status='ACTIVE',
            amount_disbursed=principal_amount,
            disbursement_date=timezone.now(),
            first_payment_date=timezone.now() + timedelta(days=30),
            maturity_date=timezone.now() + timedelta(days=30 + term_months * 30),
            application_date=application.created_at,
            approval_date=timezone.now()
        )

        # Link loan to OnlineLoanApplication if applicable
        if is_online:
            application.loan = loan
            application.save()

        messages.success(request, f'Disbursement of R {principal_amount:,.2f} processed via {provider} for {customer.first_name} {customer.last_name}.')
        del request.session['disbursement_application_id']
        return redirect('loans_staff:disbursements')

    except Exception as e:
        messages.error(request, f'Error processing integrator disbursement: {str(e)}')
        return redirect('loans_staff:disbursements')


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def disbursement_bulk(request):
    """Bulk CSV download for disbursement"""
    import csv
    from django.http import HttpResponse
    from apps.loans.models import LoanApplication
    from apps.loans.models_extended import OnlineLoanApplication
    from apps.customers.models import Customer

    application_id = request.session.get('disbursement_application_id')
    if not application_id:
        messages.error(request, 'No application selected for disbursement.')
        return redirect('loans_staff:disbursements')

    try:
        # Get application
        try:
            application = OnlineLoanApplication.objects.get(id=application_id)
            is_online = True
        except OnlineLoanApplication.DoesNotExist:
            application = LoanApplication.objects.get(id=application_id)
            is_online = False

        # Calculate amounts
        if is_online:
            principal_amount = application.required_loan
            customer_name = f"{application.first_name} {application.last_name}"
            
            # Get bank details from OnlineLoanApplication (captured during agreement)
            bank_name = application.bank_name or 'N/A'
            account_number = application.bank_account_number or application.account_number or 'N/A'
            account_type = application.bank_account_type or 'N/A'
            branch_code = application.bank_branch_code or 'N/A'
            
            # Fallback to Customer model if no bank details in application
            if not application.bank_name or not application.bank_account_number:
                try:
                    customer = Customer.objects.filter(
                        south_african_id=str(application.id_number)
                    ).first()
                    if not customer:
                        customer = Customer.objects.filter(
                            contact_number=application.cellphone_number
                        ).first()
                    if customer:
                        bank_name = customer.bank_name or bank_name
                        account_number = customer.bank_account_number or account_number
                        account_type = customer.bank_account_type or account_type
                        branch_code = customer.bank_branch_code or branch_code
                except:
                    pass
        else:
            principal_amount = application.approved_amount
            customer_name = f"{application.customer.first_name} {application.customer.last_name}"
            bank_name = application.customer.bank_name
            account_number = application.customer.bank_account_number
            account_type = application.customer.bank_account_type
            branch_code = application.customer.bank_branch_code

        # Calculate initiation fee using NCR-compliant method
        from .ncr_utils import NCRComplianceCalculator
        initiation_fee = NCRComplianceCalculator.calculate_initiation_fee(Decimal(str(principal_amount)), 'unsecured_loans')
        total_amount = principal_amount + float(initiation_fee)

        # Create CSV response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="disbursement_{application_id}.csv"'

        writer = csv.writer(response)
        writer.writerow(['Customer Name', 'Bank Name', 'Account Number', 'Account Type', 'Branch Code', 'Principal Amount', 'Initiation Fee', 'Total Amount'])
        writer.writerow([customer_name, bank_name, account_number, account_type, branch_code, principal_amount, initiation_fee, total_amount])

        del request.session['disbursement_application_id']
        return response

    except Exception as e:
        messages.error(request, f'Error generating CSV: {str(e)}')
        return redirect('loans_staff:disbursements')


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def loan_portfolio(request):
    """View all loans in the portfolio"""
    
    # Filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    agreements_filter = request.GET.get('agreements', '')
    
    loans = Loan.objects.select_related('customer', 'loan_product', 'loan_application').order_by('-created_at')
    
    if status_filter:
        loans = loans.filter(status=status_filter)
    
    if search_query:
        loans = loans.filter(
            Q(customer__first_name__icontains=search_query) |
            Q(customer__last_name__icontains=search_query) |
            Q(id__icontains=search_query)
        )
    
    # Filter by agreement acceptance
    if agreements_filter == 'accepted':
        loans = loans.filter(
            Q(loan_application__agreement_accepted=True)
        )
    elif agreements_filter == 'pending':
        loans = loans.filter(
            Q(loan_application__agreement_accepted=False)
        )
    
    # Portfolio statistics
    portfolio_stats = Loan.objects.aggregate(
        total_loans=Count('id'),
        total_disbursed=Sum('amount_disbursed'),
        total_outstanding=Sum('balance_outstanding'),
        active_loans=Count('id', filter=Q(status='ACTIVE')),
        arrears_loans=Count('id', filter=Q(status='ARREARS'))
    )
    
    # Agreement statistics
    agreement_stats = Loan.objects.aggregate(
        total_agreements=Count('id'),
        accepted_agreements=Count('id', filter=Q(loan_application__agreement_accepted=True)),
        pending_agreements=Count('id', filter=Q(loan_application__agreement_accepted=False))
    )
    
    context = {
        'loans': loans,
        'portfolio_stats': portfolio_stats,
        'agreement_stats': agreement_stats,
        'status_filter': status_filter,
        'search_query': search_query,
        'agreements_filter': agreements_filter,
        'title': 'Loan Portfolio'
    }
    
    return render(request, 'loans/loan_portfolio.html', context)


@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def loan_detail(request, loan_id):
    """Detailed view of a loan"""
    loan = get_object_or_404(
        Loan.objects.select_related('customer', 'loan_product', 'loan_application'),
        id=loan_id
    )
    
    # Get payment schedule
    try:
        from apps.payments.models import PaymentSchedule
        payment_schedule = PaymentSchedule.objects.filter(
            loan=loan
        ).order_by('installment_number')
    except:
        payment_schedule = []
    
    # Get loan documents
    documents = loan.documents.all()
    
    context = {
        'loan': loan,
        'payment_schedule': payment_schedule,
        'documents': documents,
        'title': f'Loan #{loan.id}'
    }
    
    return render(request, 'loans/loan_detail.html', context)


@login_required
@user_passes_test(is_superuser, login_url='/admin/login/')
def superuser_dashboard(request):
    """Superuser dashboard with staff management and system administration"""
    
    # Get all staff users
    staff_users = User.objects.filter(
        Q(is_staff=True) | Q(is_superuser=True)
    ).order_by('-date_joined')
    
    # Get recent activity
    recent_applications = OnlineLoanApplication.objects.all().order_by('-created_at')[:10]
    
    # System statistics
    stats = {
        'total_staff': staff_users.count(),
        'total_applications': OnlineLoanApplication.objects.count(),
        'pending_applications': OnlineLoanApplication.objects.filter(loan_approval='Pending').count(),
        'approved_applications': OnlineLoanApplication.objects.filter(loan_approval='Approved').count(),
        'active_loans': Loan.objects.filter(status='ACTIVE').count(),
    }
    
    context = {
        'staff_users': staff_users,
        'recent_applications': recent_applications,
        'stats': stats,
        'title': 'Superuser Dashboard'
    }
    
    return render(request, 'loans/superuser_dashboard.html', context)


@login_required
@user_passes_test(is_superuser, login_url='/admin/login/')
def add_staff_member(request):
    """Add a new staff member"""
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')
        is_staff = request.POST.get('is_staff') == 'on'
        is_superuser = request.POST.get('is_superuser') == 'on'
        
        try:
            # Create new user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name
            )
            
            # Set staff permissions
            user.is_staff = is_staff
            user.is_superuser = is_superuser
            user.save()
            
            messages.success(request, f'Staff member {username} has been created successfully.')
            return redirect('loans_staff:superuser_dashboard')
            
        except Exception as e:
            messages.error(request, f'Error creating staff member: {str(e)}')
    
    return render(request, 'loans/add_staff_member.html', {'title': 'Add Staff Member'})


@require_POST
@login_required
@user_passes_test(is_staff_user, login_url='/admin/login/')
def process_monthly_charges(request):
    """Process monthly charges for all active loans"""
    try:
        from django.utils import timezone
        from decimal import Decimal
        from datetime import timedelta
        from .models import Loan
        from .models_charges import MonthlyCharge, ChargeConfiguration
        import logging
        logger = logging.getLogger(__name__)
        
        # Get all active loans
        active_loans = Loan.objects.filter(status='ACTIVE')
        logger.info(f"Active loans count: {active_loans.count()}")
        logger.info(f"Active loans: {list(active_loans.values_list('id', 'status'))}")
        
        processed_loans = 0
        total_charges = Decimal('0.00')
        errors = []
        
        # Get rates from ChargeConfiguration
        service_fee_config = ChargeConfiguration.objects.filter(config_type='SERVICE_FEE').first()
        interest_config = ChargeConfiguration.objects.filter(config_type='INTEREST_RATE').first()
        insurance_config = ChargeConfiguration.objects.filter(config_type='INSURANCE_RATE').first()
        
        logger.info(f"Service Fee Config: {service_fee_config.value if service_fee_config else None} ({service_fee_config.calculation_method if service_fee_config else None})")
        logger.info(f"Interest Config: {interest_config.value if interest_config else None} ({interest_config.calculation_method if interest_config else None})")
        logger.info(f"Insurance Config: {insurance_config.value if insurance_config else None} ({insurance_config.calculation_method if insurance_config else None})")
        
        for loan in active_loans:
            try:
                logger.info(f"Processing loan {loan.id}")
                
                # Get current date and period
                current_date = timezone.now().date()
                
                # Check if charges already exist for this loan and date
                existing_charges = MonthlyCharge.objects.filter(
                    loan=loan,
                    charge_date=current_date
                ).values_list('charge_type', flat=True)
                
                logger.info(f"Loan {loan.id} existing charges: {list(existing_charges)}")
                
                # Calculate monthly service fee using configured rate and method
                if service_fee_config:
                    if service_fee_config.calculation_method == 'FIXED':
                        monthly_service_fee = service_fee_config.value
                    else:  # PERCENTAGE
                        monthly_service_fee = (loan.principal_amount * service_fee_config.value) / Decimal('100')
                else:
                    monthly_service_fee = (loan.principal_amount * Decimal('0.05')) / Decimal('12')
                
                # Calculate monthly interest using loan's own interest rate or configured rate
                if loan.interest_rate:
                    # Use loan's own interest rate
                    balance = loan.balance_outstanding
                    # Find last interest charge for this loan
                    last_interest_charge = MonthlyCharge.objects.filter(
                        loan=loan,
                        charge_type='INTEREST'
                    ).order_by('-charge_date').first()
                    
                    # Calculate days since last interest charge
                    if last_interest_charge:
                        days_since_last_charge = (current_date - last_interest_charge.charge_date).days
                    else:
                        # No previous interest charge, use disbursement date
                        base_date = loan.disbursement_date if loan.disbursement_date else loan.created_at
                        days_since_last_charge = (current_date - base_date.date()).days if base_date else 30
                    
                    # Ensure at least 1 day
                    days_since_last_charge = max(days_since_last_charge, 1)
                    
                    # Daily rate = (annual rate / 100) / 365
                    daily_rate = (loan.interest_rate / Decimal('100')) / Decimal('365')
                    # Interest = balance × daily rate × days
                    monthly_interest = balance * daily_rate * days_since_last_charge
                elif interest_config:
                    if interest_config.calculation_method == 'FIXED':
                        monthly_interest = interest_config.value
                    else:  # PERCENTAGE (daily interest rate on balance outstanding)
                        # Use balance outstanding instead of principal
                        balance = loan.balance_outstanding
                        # Find last interest charge for this loan
                        last_interest_charge = MonthlyCharge.objects.filter(
                            loan=loan,
                            charge_type='INTEREST'
                        ).order_by('-charge_date').first()
                        
                        # Calculate days since last interest charge
                        if last_interest_charge:
                            days_since_last_charge = (current_date - last_interest_charge.charge_date).days
                        else:
                            # No previous interest charge, use disbursement date
                            base_date = loan.disbursement_date if loan.disbursement_date else loan.created_at
                            days_since_last_charge = (current_date - base_date.date()).days if base_date else 30
                        
                        # Ensure at least 1 day
                        days_since_last_charge = max(days_since_last_charge, 1)
                        
                        # Daily rate = (annual rate / 100) / 365
                        daily_rate = (interest_config.value / Decimal('100')) / Decimal('365')
                        # Interest = balance × daily rate × days
                        monthly_interest = balance * daily_rate * days_since_last_charge
                else:
                    monthly_interest = (loan.principal_amount * loan.interest_rate) / Decimal('100') / Decimal('12')
                
                # Calculate monthly insurance using configured rate and method
                if insurance_config:
                    if insurance_config.calculation_method == 'FIXED':
                        monthly_insurance = insurance_config.value
                    else:  # PERCENTAGE
                        monthly_insurance = (loan.principal_amount * insurance_config.value) / Decimal('100')
                else:
                    monthly_insurance = (loan.principal_amount * Decimal('0.02')) / Decimal('12')
                
                logger.info(f"Loan {loan.id} charges - Service Fee: {monthly_service_fee}, Interest: {monthly_interest}, Insurance: {monthly_insurance}")
                
                period_start = current_date.replace(day=1)  # First day of current month
                period_end = (period_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)  # Last day of current month
                
                # Create service fee charge if it doesn't already exist
                if 'SERVICE_FEE' not in existing_charges:
                    service_fee_charge = MonthlyCharge.objects.create(
                        loan=loan,
                        charge_type='SERVICE_FEE',
                        charge_amount=monthly_service_fee,
                        charge_date=current_date,
                        period_start=period_start,
                        period_end=period_end,
                        principal_balance=loan.principal_amount,
                        days_in_period=30,
                        reference_number=f'SF-{loan.id}-{current_date.strftime("%Y%m")}',
                        applied_by=request.user
                    )
                    logger.info(f"Created service fee charge {service_fee_charge.id} for loan {loan.id}")
                else:
                    logger.info(f"Service fee charge already exists for loan {loan.id}, skipping")
                
                # Create interest charge if it doesn't already exist
                if 'INTEREST' not in existing_charges:
                    interest_charge = MonthlyCharge.objects.create(
                        loan=loan,
                        charge_type='INTEREST',
                        charge_amount=monthly_interest,
                        charge_date=current_date,
                        period_start=period_start,
                        period_end=period_end,
                        principal_balance=loan.principal_amount,
                        interest_rate=loan.interest_rate,
                        days_in_period=30,
                        reference_number=f'IN-{loan.id}-{current_date.strftime("%Y%m")}',
                        applied_by=request.user
                    )
                    logger.info(f"Created interest charge {interest_charge.id} for loan {loan.id}")
                else:
                    logger.info(f"Interest charge already exists for loan {loan.id}, skipping")
                
                # Create insurance charge if it doesn't already exist
                if 'INSURANCE' not in existing_charges:
                    insurance_charge = MonthlyCharge.objects.create(
                        loan=loan,
                        charge_type='INSURANCE',
                        charge_amount=monthly_insurance,
                        charge_date=current_date,
                        period_start=period_start,
                        period_end=period_end,
                        principal_balance=loan.principal_amount,
                        days_in_period=30,
                        reference_number=f'INS-{loan.id}-{current_date.strftime("%Y%m")}',
                        applied_by=request.user
                    )
                    logger.info(f"Created insurance charge {insurance_charge.id} for loan {loan.id}")
                else:
                    logger.info(f"Insurance charge already exists for loan {loan.id}, skipping")
                
                processed_loans += 1
                total_charges += monthly_service_fee + monthly_interest + monthly_insurance
                
            except Exception as e:
                logger.error(f'Error processing loan {loan.id}: {str(e)}')
                import traceback
                logger.error(traceback.format_exc())
                errors.append(f'Error processing loan {loan.id}: {str(e)}')
                continue
        
        return JsonResponse({
            'success': True,
            'processed_loans': processed_loans,
            'total_charges': float(total_charges),
            'errors': errors
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)
