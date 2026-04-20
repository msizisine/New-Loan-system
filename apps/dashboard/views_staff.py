from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.contrib import messages
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.db.models import Q, Count, Sum, Avg
from django.utils import timezone
from datetime import timedelta

from apps.loans.models_extended import OnlineLoanApplication
from apps.customers.models import Customer
from .forms import StaffLoginForm, UserCreationForm


def staff_login(request):
    """Staff login view"""
    if request.method == 'POST':
        form = StaffLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            # Try to authenticate user
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name}!')
                
                # Redirect superusers to admin dashboard, staff to staff dashboard
                if user.is_superuser:
                    return redirect('admin_panel:dashboard')
                else:
                    return redirect('dashboard:staff_dashboard')
            else:
                messages.error(request, 'Invalid username or password. Please try again.')
    else:
        form = StaffLoginForm()
    
    return render(request, 'dashboard/staff_login.html', {'form': form})


@login_required
def staff_logout(request):
    """Staff logout view"""
    messages.info(request, 'You have been successfully logged out.')
    return redirect('/account/login/')


class StaffDashboardView(LoginRequiredMixin, TemplateView):
    """Staff dashboard view"""
    template_name = 'dashboard/staff_dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add user role information
        context['is_superuser'] = self.request.user.is_superuser
        context['is_staff'] = self.request.user.is_staff
        
        # Get today's statistics
        today = timezone.now().date()
        
        # Loan applications
        total_applications = OnlineLoanApplication.objects.count()
        today_applications = OnlineLoanApplication.objects.filter(created_at=today).count()
        pending_applications = OnlineLoanApplication.objects.filter(loan_approval='Pending').count()
        approved_applications = OnlineLoanApplication.objects.filter(loan_approval='Approved').count()
        
        # Recent applications
        recent_applications = OnlineLoanApplication.objects.order_by('-created_at')[:10]
        
        # Applications by status
        status_stats = OnlineLoanApplication.objects.values('loan_approval').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Monthly applications trend (last 6 months)
        six_months_ago = today - timedelta(days=180)
        monthly_stats = OnlineLoanApplication.objects.filter(
            created_at__gte=six_months_ago
        ).extra(
            select={'month': 'strftime("%%Y-%%m", created_at)'}
        ).values('month').annotate(
            count=Count('id')
        ).order_by('month')
        
        # Total loan amounts
        total_loan_amount = OnlineLoanApplication.objects.aggregate(
            total=Sum('required_loan')
        )['total'] or 0
        
        # Average loan amount
        avg_loan_amount = OnlineLoanApplication.objects.aggregate(
            avg=Avg('required_loan')
        )['avg'] or 0
        
        # Customer statistics
        total_customers = Customer.objects.count()
        
        context.update({
            'total_applications': total_applications,
            'today_applications': today_applications,
            'pending_applications': pending_applications,
            'approved_applications': approved_applications,
            'recent_applications': recent_applications,
            'status_stats': status_stats,
            'monthly_stats': monthly_stats,
            'total_loan_amount': total_loan_amount,
            'avg_loan_amount': avg_loan_amount,
            'total_customers': total_customers,
        })
        
        return context


class ApplicationManagementView(LoginRequiredMixin, TemplateView):
    """Application management view for staff"""
    template_name = 'dashboard/applications.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get filter parameters
        status_filter = self.request.GET.get('status', '')
        search_query = self.request.GET.get('search', '')
        
        # Base queryset
        applications = OnlineLoanApplication.objects.all()
        
        # Apply filters
        if status_filter:
            applications = applications.filter(loan_approval=status_filter)
        
        if search_query:
            applications = applications.filter(
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query) |
                Q(account_number__icontains=search_query) |
                Q(emailaddress__icontains=search_query)
            )
        
        # Order by most recent
        applications = applications.order_by('-created_at')
        
        context.update({
            'applications': applications,
            'status_filter': status_filter,
            'search_query': search_query,
        })
        
        return context


@login_required
def update_application_status(request):
    """Update application status via AJAX"""
    if request.method == 'POST':
        application_id = request.POST.get('application_id')
        new_status = request.POST.get('status')
        notes = request.POST.get('notes', '')
        
        try:
            application = OnlineLoanApplication.objects.get(id=application_id)
            old_status = application.loan_approval
            application.loan_approval = new_status
            application.save()
            
            # Log the status change
            from apps.customers.models import CustomerNote
            CustomerNote.objects.create(
                customer=None,  # We don't have customer linked to online applications yet
                note_type='STATUS_CHANGE',
                content=f'Application status changed from {old_status} to {new_status}. {notes}',
                created_by=request.user
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Application status updated to {new_status}'
            })
            
        except OnlineLoanApplication.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Application not found'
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
def create_staff_user(request):
    """Create new staff user (for admin users only)"""
    if not request.user.is_superuser:
        messages.error(request, 'You do not have permission to create staff users.')
        return redirect('dashboard:staff_dashboard')
    
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Staff user {user.username} created successfully!')
            return redirect('dashboard:staff_dashboard')
    else:
        form = UserCreationForm()
    
    return render(request, 'dashboard/create_staff.html', {'form': form})
