from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.generic import CreateView, DetailView, ListView
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.db.models import Q
import json

from .models_extended import OnlineLoanApplication, BankStatement
from .forms import OnlineLoanApplicationForm, DocumentUploadForm
from .email_utils import send_loan_application_email


class LoanApplicationView(CreateView):
    """Main loan application form view"""
    model = OnlineLoanApplication
    form_class = OnlineLoanApplicationForm
    template_name = 'loans/loan_application.html'
    success_url = reverse_lazy('loans_online:loan_application_success')
    
    def form_valid(self, form):
        try:
            # Check if applicant already has an active loan
            from apps.loans.models import Loan
            from apps.customers.models import Customer
            
            # Try to find customer by ID number or email
            id_number = form.cleaned_data.get('id_number')
            email = form.cleaned_data.get('emailaddress')
            
            existing_active_loan = False
            if id_number:
                existing_active_loan = Loan.objects.filter(
                    south_african_id=id_number,
                    status__in=['ACTIVE', 'ARREARS']
                ).exists()
            
            if not existing_active_loan and email:
                existing_active_loan = Loan.objects.filter(
                    customer__user__email=email,
                    status__in=['ACTIVE', 'ARREARS']
                ).exists()
            
            if existing_active_loan:
                messages.error(
                    self.request,
                    'You already have an active loan. Multiple active loans are not allowed. Please complete your current loan before applying for a new one.'
                )
                return self.form_invalid(form)
            
            # Add IP and user agent for security
            form.instance.ip_address = self.get_client_ip()
            form.instance.user_agent = self.request.META.get('HTTP_USER_AGENT', '')

            # Set initial approval status
            form.instance.loan_approval = 'Pending'

            # Generate account number
            if not form.instance.account_number:
                import random
                import string
                account_prefix = 'LSD'
                account_suffix = ''.join(random.choices(string.digits, k=8))
                form.instance.account_number = f"{account_prefix}{account_suffix}"

            # Save the form first
            self.object = form.save()

            # Handle multiple bank statement uploads
            bank_statements = self.request.FILES.getlist('bank_statements')
            if bank_statements:
                for file in bank_statements:
                    BankStatement.objects.create(
                        application=self.object,
                        file=file
                    )

            # Send email notifications
            try:
                send_loan_application_email(self.object)
                messages.info(
                    self.request,
                    'Email confirmation has been sent to your email address.'
                )
            except Exception as e:
                # Log the error but don't fail the submission
                print(f"Email notification failed: {str(e)}")
                messages.warning(
                    self.request,
                    'Your application was submitted successfully, but email confirmation failed. Please save your application number.'
                )

            messages.success(
                self.request,
                'Your loan application has been submitted successfully! We will review it and contact you soon.'
            )
            return super().form_valid(form)

        except Exception as e:
            messages.error(
                self.request,
                f'An error occurred while submitting your application: {str(e)}'
            )
            return self.form_invalid(form)
    
    def get_client_ip(self):
        """Get client IP address"""
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = self.request.META.get('REMOTE_ADDR')
        return ip
    
    def form_invalid(self, form):
        """Handle form validation errors"""
        # Add specific error messages for common issues
        if form.errors:
            error_messages = []
            for field, errors in form.errors.items():
                for error in errors:
                    error_messages.append(f"{field}: {error}")
            
            messages.error(
                self.request,
                f'Please correct the following errors: {" | ".join(error_messages)}'
            )
        else:
            messages.error(
                self.request,
                'Please correct the errors in the form and try again.'
            )
        
        return super().form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Apply for a Loan'
        context['max_loan_amount'] = 50000  # Maximum loan amount
        context['min_loan_amount'] = 1000   # Minimum loan amount
        return context


class LoanApplicationSuccessView(DetailView):
    """Success page after application submission"""
    model = OnlineLoanApplication
    template_name = 'loans/application_success.html'
    context_object_name = 'application'
    
    def get_object(self):
        # Get the most recent application for this session
        return OnlineLoanApplication.objects.filter(
            ip_address=self.get_client_ip()
        ).order_by('-created_at').first()
    
    def get_client_ip(self):
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = self.request.META.get('REMOTE_ADDR')
        return ip


class DocumentUploadView(LoginRequiredMixin, DetailView):
    """View for uploading FICA documents"""
    model = OnlineLoanApplication
    form_class = DocumentUploadForm
    template_name = 'loans/document_upload.html'
    context_object_name = 'application'
    
    def get_object(self):
        return get_object_or_404(
            OnlineLoanApplication, 
            account_number=self.kwargs['account_number']
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = DocumentUploadForm(instance=self.get_object())
        return context
    
    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = DocumentUploadForm(request.POST, request.FILES, instance=self.object)
        
        if form.is_valid():
            form.save()
            messages.success(request, 'Documents uploaded successfully!')
            return redirect('loans_online:loan_application_status', account_number=self.object.account_number)
        
        return self.form_invalid(form)
    
    def form_invalid(self, form):
        """Handle form validation errors"""
        # Add specific error messages for common issues
        if form.errors:
            error_messages = []
            for field, errors in form.errors.items():
                for error in errors:
                    error_messages.append(f"{field}: {error}")
            
            messages.error(
                self.request,
                f'Please correct the following errors: {" | ".join(error_messages)}'
            )
        else:
            messages.error(
                self.request,
                'Please correct the errors in the form and try again.'
            )
        
        return super().form_invalid(form)


class ApplicationStatusView(DetailView):
    """View application status"""
    model = OnlineLoanApplication
    template_name = 'loans/application_status.html'
    context_object_name = 'application'
    
    def get_object(self):
        return get_object_or_404(
            OnlineLoanApplication, 
            account_number=self.kwargs['account_number']
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        application = self.get_object()
        
        # Calculate affordability metrics
        context['affordability_score'] = application.calculate_affordability_score()
        context['total_expenses'] = application.total_expenses
        context['net_disposable_income'] = application.net_disposable_income
        context['affordability_ratio'] = application.affordability_ratio
        context['is_affordable'] = application.is_affordable()
        
        # Document status
        context['has_all_documents'] = all([
            application.support_doc,
            application.support_doc1,
            application.support_doc2,
            application.support_doc3
        ])
        
        return context


class ApplicationListView(ListView):
    """List all applications (for admin)"""
    model = OnlineLoanApplication
    template_name = 'loans/application_list.html'
    context_object_name = 'applications'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by status if provided
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(loan_approval=status_filter)
        
        # Search functionality
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query) |
                Q(id_number__icontains=search_query) |
                Q(cellphone_number__icontains=search_query) |
                Q(emailaddress__icontains=search_query)
            )
        
        return queryset.order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_choices'] = OnlineLoanApplication._meta.get_field('loan_approval').choices
        context['current_status'] = self.request.GET.get('status', '')
        context['search_query'] = self.request.GET.get('search', '')
        return context



@method_decorator(csrf_exempt, name='dispatch')
class AffordabilityCheckView(View):
    """AJAX endpoint for real-time affordability checking"""
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            
            # Extract financial data
            net_pay = int(data.get('net_pay', 0))
            expenses = int(data.get('total_expenses', 0))
            loan_amount = int(data.get('required_loan', 0))
            loan_period = int(data.get('loan_period', 1))
            
            # Calculate affordability
            disposable_income = net_pay - expenses
            monthly_payment = loan_amount / loan_period
            
            # Check NCR guidelines
            affordable = True
            warnings = []
            
            if expenses > (net_pay * 0.6):
                affordable = False
                warnings.append('Total expenses exceed 60% of net income')
            
            if monthly_payment > (net_pay * 0.3):
                affordable = False
                warnings.append('Monthly payment exceeds 30% of net income')
            
            if disposable_income <= 0:
                affordable = False
                warnings.append('No disposable income available')
            
            if loan_amount > (net_pay * 3):
                warnings.append('Loan amount is high compared to income')
            
            response_data = {
                'affordable': affordable,
                'disposable_income': disposable_income,
                'affordability_ratio': (expenses / net_pay * 100) if net_pay > 0 else 100,
                'monthly_payment': monthly_payment,
                'warnings': warnings
            }
            
            return JsonResponse(response_data)
            
        except (ValueError, TypeError, json.JSONDecodeError):
            return JsonResponse({'error': 'Invalid data provided'}, status=400)
    
    def get(self, request):
        return JsonResponse({'error': 'Method not allowed'}, status=405)
