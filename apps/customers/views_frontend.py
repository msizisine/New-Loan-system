from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib.auth.models import User
from django.views.generic import TemplateView, DetailView, ListView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.utils import timezone
from django.http import JsonResponse
from django.contrib import messages
from django.core.cache import cache
import json
import random
import string
import logging

logger = logging.getLogger(__name__)

from .models import Customer, FICADocument, CreditCheck, CustomerNote
from apps.loans.models_extended import OnlineLoanApplication
from apps.loans.models import Loan
from apps.loans.services_transactions import PDFStatementService
from .forms import CustomerLoginForm, CustomerRegistrationForm, LoanVerificationForm, PasswordSetupForm
from datetime import date


def customer_login(request):
    """Customer login view"""
    if request.method == 'POST':
        form = CustomerLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            # Try to authenticate user
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, 'Welcome back to Lesedi Cash!')
                return redirect('customers_frontend:customer_dashboard')
            else:
                messages.error(request, 'Invalid email/ID or password. Please try again.')
    else:
        form = CustomerLoginForm()
    
    return render(request, 'customers/login.html', {'form': form})


def customer_register(request):
    """Customer registration view - multi-step process"""
    step = request.GET.get('step', '1')
    logger.info(f"Registration step: {step}")
    
    # Step 1: Loan verification
    if step == '1':
        if request.method == 'POST':
            messages.info(request, 'POST request received')
            form = LoanVerificationForm(request.POST)
            if form.is_valid():
                loan_account_number = form.cleaned_data.get('loan_account_number')
                messages.info(request, f'Loan account number: {loan_account_number}')
                
                # Check if loan exists by loan ID or loan's south_african_id
                loan = Loan.objects.filter(
                    Q(id=loan_account_number) | 
                    Q(south_african_id=loan_account_number)
                ).first()
                
                if loan:
                    # Generate OTP
                    otp = ''.join(random.choices(string.digits, k=6))
                    
                    # Store OTP in cache for 10 minutes
                    cache_key = f'otp_{loan_account_number}'
                    cache.set(cache_key, otp, 600)
                    
                    # Also store loan account number for later use
                    cache.set(f'loan_account_{otp}', loan_account_number, 600)
                    
                    # Send OTP via email (for now, just show in message for testing)
                    messages.info(request, f'OTP sent to email: {otp} (for testing purposes)')
                    
                    # Redirect to OTP verification step
                    return redirect(f'/account/register/?step=2&loan_account={loan_account_number}')
                else:
                    messages.error(request, 'No loan found with this account number or ID number. Please contact support.')
            else:
                messages.error(request, f'Form errors: {form.errors}')
        else:
            form = LoanVerificationForm()
        
        return render(request, 'customers/register_step1.html', {'form': form})
    
    # Step 2: OTP verification
    elif step == '2':
        loan_account = request.GET.get('loan_account', '')
        
        if request.method == 'POST':
            otp = request.POST.get('otp')
            cache_key = f'otp_{loan_account}'
            cached_otp = cache.get(cache_key)
            
            if cached_otp and otp == cached_otp:
                # OTP verified, get loan details
                loan = Loan.objects.filter(
                    Q(id=loan_account) | 
                    Q(south_african_id=loan_account)
                ).first()
                
                if loan and loan.customer:
                    # Store customer data in session for registration
                    request.session['verified_loan_account'] = loan_account
                    request.session['customer_data'] = {
                        'first_name': loan.customer.first_name,
                        'last_name': loan.customer.last_name,
                        'south_african_id': loan.customer.south_african_id,
                        'email_address': loan.customer.email_address,
                        'contact_number': loan.customer.contact_number,
                        'physical_address': loan.customer.physical_address,
                        'employer_name': loan.customer.employer_name,
                        'monthly_income': str(loan.customer.monthly_income) if loan.customer.monthly_income else None,
                    }
                    
                    # Determine username (default to email address)
                    username = loan.customer.email_address if loan.customer.email_address else (str(loan.id) if loan.id else loan.customer.south_african_id)
                    request.session['username'] = username
                    
                    # Redirect to registration form step
                    return redirect(f'/account/register/?step=3')
                else:
                    messages.error(request, 'Could not find customer associated with this loan.')
            else:
                messages.error(request, 'Invalid or expired OTP. Please try again.')
        
        return render(request, 'customers/register_step2.html', {'loan_account': loan_account})
    
    # Step 3: Complete registration
    elif step == '3':
        # Check if user has verified their loan
        if not request.session.get('verified_loan_account'):
            messages.error(request, 'Please verify your loan account first.')
            return redirect('/account/register/?step=1')
        
        if request.method == 'POST':
            form = PasswordSetupForm(request.POST)
            if form.is_valid():
                # Get data from form and session
                password = form.cleaned_data.get('password')
                customer_data = request.session.get('customer_data', {})
                south_african_id = customer_data.get('south_african_id')
                
                # Prevent staff registration
                if customer_data.get('email_address', '').endswith('@lesedi.co.za'):
                    messages.error(request, 'Staff accounts cannot be registered through this form.')
                    return redirect('/account/register/?step=1')
                
                # Get username from session or use south_african_id
                username = request.session.get('username') or south_african_id
                
                # Check if user already exists with this username
                try:
                    user = User.objects.get(username=username)
                    # Update existing user's password
                    user.set_password(password)
                    user.email = customer_data.get('email_address')
                    user.first_name = customer_data.get('first_name')
                    user.last_name = customer_data.get('last_name')
                    user.save()
                except User.DoesNotExist:
                    # Create new Django user account
                    user = User.objects.create_user(
                        username=username,
                        email=customer_data.get('email_address'),
                        password=password,
                        first_name=customer_data.get('first_name'),
                        last_name=customer_data.get('last_name')
                    )
                
                # Create or update customer
                customer, created = Customer.objects.get_or_create(
                    email_address=customer_data.get('email_address'),
                    defaults={
                        'user': user,
                        'south_african_id': south_african_id,
                        'contact_number': customer_data.get('contact_number'),
                        'physical_address': customer_data.get('physical_address'),
                        'employer_name': customer_data.get('employer_name'),
                        'monthly_income': customer_data.get('monthly_income'),
                        'first_name': customer_data.get('first_name'),
                        'last_name': customer_data.get('last_name'),
                        'date_of_birth': '1990-01-01',  # Default date of birth
                    }
                )
                
                if not created:
                    # Update existing customer with new data
                    customer.user = user
                    customer.south_african_id = south_african_id
                    customer.contact_number = customer_data.get('contact_number')
                    customer.physical_address = customer_data.get('physical_address')
                    customer.employer_name = customer_data.get('employer_name')
                    customer.monthly_income = customer_data.get('monthly_income')
                    customer.first_name = customer_data.get('first_name')
                    customer.last_name = customer_data.get('last_name')
                    customer.save()
                
                # Clear session data
                request.session.pop('verified_loan_account', None)
                request.session.pop('customer_data', None)
                request.session.pop('username', None)
                
                # Auto-login user
                from django.contrib.auth import authenticate
                user.backend = 'django.contrib.auth.backends.ModelBackend'
                login(request, user)
                messages.success(request, 'Your account has been created successfully! Welcome to Lesedi Cash.')
                return redirect('customers_frontend:customer_dashboard')
        else:
            # Pre-fill form with customer data from loan verification
            form = PasswordSetupForm()
        
        return render(request, 'customers/register_step3.html', {'form': form, 'customer_data': request.session.get('customer_data', {})})
    
    else:
        return redirect('/account/register/?step=1')


class CustomerDashboardView(LoginRequiredMixin, TemplateView):
    """Customer dashboard view"""
    template_name = 'customers/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get customer profile
        try:
            customer = Customer.objects.get(user=user)
        except Customer.DoesNotExist:
            customer = None
        
        # Get active loans
        active_loans = []
        if customer:
            from apps.loans.models import Loan
            active_loans = Loan.objects.filter(
                customer=customer, 
                status__in=['ACTIVE', 'ARREARS']
            ).order_by('-created_at')
        
        # Get recent applications
        recent_applications = []
        if customer:
            recent_applications = OnlineLoanApplication.objects.filter(
                first_name=customer.first_name,
                last_name=customer.last_name
            ).order_by('-created_at')[:5]
        
        # Calculate account summary
        total_borrowed = 0
        total_repaid = 0
        total_outstanding = 0
        credit_score = 0
        
        if customer:
            from apps.loans.models import Loan
            loans = Loan.objects.filter(customer=customer)
            total_borrowed = sum(loan.principal_amount for loan in loans)
            total_repaid = sum(loan.total_paid for loan in loans)
            total_outstanding = sum(loan.balance_outstanding for loan in loans)
            credit_score = customer.credit_score or 0
        
        # Get upcoming payments
        upcoming_payments = []
        if customer:
            from apps.payments.models import PaymentSchedule
            from datetime import timedelta
            
            # First try to get from payment schedules
            payment_schedules = PaymentSchedule.objects.filter(
                loan__customer=customer,
                is_paid=False,
                due_date__gte=timezone.now().date()
            ).order_by('due_date')[:5]
            
            # Convert QuerySet to list
            upcoming_payments = list(payment_schedules)
            
            # If no payment schedules exist, calculate from active loans
            if not upcoming_payments:
                for loan in active_loans:
                    if loan.first_payment_date and loan.status == 'ACTIVE':
                        for i in range(1, min(6, loan.term_months + 1)):
                            due_date = loan.first_payment_date + timedelta(days=(i-1)*30)
                            if due_date >= timezone.now().date():
                                upcoming_payments.append({
                                    'installment_number': i,
                                    'due_date': due_date,
                                    'amount_due': loan.monthly_payment,
                                    'is_paid': False
                                })
                                if len(upcoming_payments) >= 5:
                                    break
                    if len(upcoming_payments) >= 5:
                        break
        
        context.update({
            'customer': customer,
            'active_loans': active_loans,
            'recent_applications': recent_applications,
            'total_borrowed': total_borrowed,
            'total_repaid': total_repaid,
            'total_outstanding': total_outstanding,
            'credit_score': credit_score,
            'upcoming_payments': upcoming_payments,
        })
        
        return context


class ApplicationListView(LoginRequiredMixin, ListView):
    """List of customer's loan applications"""
    model = OnlineLoanApplication
    template_name = 'customers/application_list.html'
    context_object_name = 'applications'
    paginate_by = 10
    
    def get_queryset(self):
        user = self.request.user
        try:
            customer = Customer.objects.get(user=user)
            return OnlineLoanApplication.objects.filter(
                first_name=customer.first_name,
                last_name=customer.last_name
            ).order_by('-created_at')
        except Customer.DoesNotExist:
            return OnlineLoanApplication.objects.none()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'My Applications'
        return context


class DocumentUploadView(LoginRequiredMixin, TemplateView):
    """Document upload interface"""
    template_name = 'customers/documents.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        try:
            customer = Customer.objects.get(user=user)
            
            # Get FICA documents
            fica_documents = FICADocument.objects.filter(customer=customer)
            
            context.update({
                'customer': customer,
                'fica_documents': fica_documents,
                'has_all_documents': fica_documents.count() >= 3,  # ID, Proof of Residence, Bank Statements
            })
        except Customer.DoesNotExist:
            context.update({
                'customer': None,
                'fica_documents': [],
                'has_all_documents': False
            })
        
        return context


class ProfileView(LoginRequiredMixin, TemplateView):
    """Customer profile management"""
    template_name = 'customers/profile.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        try:
            customer = Customer.objects.get(user=user)
            context['customer'] = customer
        except Customer.DoesNotExist:
            context['customer'] = None
        
        return context


class SupportView(LoginRequiredMixin, TemplateView):
    """Customer support page"""
    template_name = 'customers/support.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Support'
        return context


@login_required
def upload_document(request):
    """Handle document upload via AJAX"""
    if request.method == 'POST':
        user = request.user
        try:
            customer = Customer.objects.get(user=user)
            
            document_type = request.POST.get('document_type')
            document_file = request.FILES.get('document')
            
            if document_file:
                # Create FICA document
                fica_doc = FICADocument.objects.create(
                    customer=customer,
                    document_type=document_type,
                    document_file=document_file,
                    verified=False
                )
                
                return JsonResponse({
                    'success': True,
                    'document_id': fica_doc.id,
                    'message': 'Document uploaded successfully'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'No file provided'
                })
                
        except Customer.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Customer profile not found'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


@login_required
def update_profile(request):
    """Update customer profile via AJAX"""
    if request.method == 'POST':
        user = request.user
        try:
            customer = Customer.objects.get(user=user)
            
            # Update fields
            customer.contact_number = request.POST.get('contact_number', customer.contact_number)
            customer.email_address = request.POST.get('email_address', customer.email_address)
            customer.physical_address = request.POST.get('physical_address', customer.physical_address)
            customer.employer_name = request.POST.get('employer_name', customer.employer_name)
            customer.monthly_income = request.POST.get('monthly_income', customer.monthly_income)
            
            customer.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Profile updated successfully'
            })
            
        except Customer.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Customer profile not found'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })
