from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.db.models import Q

from .forms_unified import UnifiedLoginForm, UnifiedRegistrationForm
from apps.customers.models import Customer


def unified_login(request):
    """Unified login view for all user types"""
    if request.method == 'POST':
        form = UnifiedLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            # Try to authenticate user
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                
                # Determine user type and redirect appropriately
                if user.is_superuser:
                    messages.success(request, 'Welcome back, Administrator!')
                    return redirect('/admin/')
                elif user.is_staff:
                    messages.success(request, f'Welcome back, {user.first_name}!')
                    return redirect('dashboard:staff_dashboard')
                else:
                    messages.success(request, f'Welcome back, {user.first_name}!')
                    return redirect('customers_frontend:customer_dashboard')
            else:
                messages.error(request, 'Invalid credentials. Please try again.')
    else:
        form = UnifiedLoginForm()
    
    return render(request, 'loans/unified_login.html', {'form': form})


def unified_register(request):
    """Unified registration view"""
    if request.method == 'POST':
        form = UnifiedRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Determine success message based on user type
            user_type = form.cleaned_data.get('user_type', 'customer')
            if user_type == 'staff':
                messages.success(request, 'Your staff account has been created! Please log in.')
            else:
                messages.success(request, 'Your customer account has been created! Please log in.')
            
            return redirect('loans:unified_login')
    else:
        form = UnifiedRegistrationForm()
    
    return render(request, 'loans/unified_register.html', {'form': form})


@login_required
def unified_logout(request):
    """Unified logout view"""
    messages.info(request, 'You have been successfully logged out.')
    return redirect('loans:unified_login')


@login_required
def unified_dashboard(request):
    """Unified dashboard that redirects based on user type"""
    user = request.user
    
    if user.is_superuser:
        return redirect('/admin/')
    elif user.is_staff:
        return redirect('dashboard:staff_dashboard')
    else:
        return redirect('customers_frontend:customer_dashboard')


@login_required
def get_user_profile(request):
    """Get user profile information via AJAX"""
    user = request.user
    
    try:
        if user.is_staff:
            # Staff profile
            profile_data = {
                'user_type': 'staff',
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
            }
        else:
            # Customer profile
            try:
                customer = Customer.objects.get(user=user)
                profile_data = {
                    'user_type': 'customer',
                    'first_name': customer.first_name,
                    'last_name': customer.last_name,
                    'email': customer.email_address,
                    'contact_number': customer.contact_number,
                    'id_number': customer.id_number,
                    'monthly_income': customer.monthly_income,
                }
            except Customer.DoesNotExist:
                profile_data = {
                    'user_type': 'customer',
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'email': user.email,
                }
        
        return JsonResponse({'success': True, 'profile': profile_data})
    
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


class UnifiedHomeView(TemplateView):
    """Unified home view that shows different content based on user status"""
    template_name = 'loans/unified_home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        if self.request.user.is_authenticated:
            user = self.request.user
            if user.is_superuser:
                context['user_type'] = 'admin'
                context['dashboard_url'] = '/admin/'
            elif user.is_staff:
                context['user_type'] = 'staff'
                context['dashboard_url'] = '/staff/'
            else:
                context['user_type'] = 'customer'
                context['dashboard_url'] = '/customer/dashboard/'
        else:
            context['user_type'] = None
        
        return context
