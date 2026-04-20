from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth.models import User
from django.contrib.auth import update_session_auth_hash
import random
from django.core.mail import send_mail
from django.conf import settings


def unified_login(request):
    """
    Unified login view that redirects staff users to staff dashboard
    and regular users to customer dashboard
    """
    # Check if user is already authenticated
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect('admin_panel:dashboard')
        elif request.user.is_staff:
            return redirect('loans_staff:staff_dashboard')
        else:
            try:
                from apps.customers.models import Customer
                customer = Customer.objects.get(user=request.user)
                return redirect('customers_frontend:customer_dashboard')
            except Customer.DoesNotExist:
                return redirect('/')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Try to authenticate with provided username first
        user = authenticate(request, username=username, password=password)
        
        # If direct authentication fails, try alternative identifiers
        if user is None:
            from apps.customers.models import Customer
            from apps.loans.models import Loan
            from django.db.models import Q
            
            # Try South African ID number
            try:
                customer = Customer.objects.get(south_african_id=username)
                if customer.user:
                    user = authenticate(request, username=customer.user.username, password=password)
            except Customer.DoesNotExist:
                pass
            
            # Try loan account number if still not found
            if user is None:
                try:
                    loan = Loan.objects.filter(account_number=username).first()
                    if loan and loan.customer and loan.customer.user:
                        user = authenticate(request, username=loan.customer.user.username, password=password)
                except:
                    pass
        
        if user is not None:
            login(request, user)
            
            # Check if user is staff or admin
            if user.is_superuser:
                messages.success(request, f'Welcome back, {user.get_full_name() or username}!')
                return redirect('admin_panel:dashboard')
            elif user.is_staff:
                messages.success(request, f'Welcome back, {user.get_full_name() or username}!')
                return redirect('loans_staff:staff_dashboard')
            else:
                # Check if user has a customer profile
                try:
                    from apps.customers.models import Customer
                    customer = Customer.objects.get(user=user)
                    messages.success(request, f'Welcome back to Lesedi Cash, {customer.full_name}!')
                    return redirect('customers_frontend:customer_dashboard')
                except Customer.DoesNotExist:
                    messages.success(request, 'Welcome back!')
                    return redirect('/')
        else:
            messages.error(request, 'Invalid username, ID number, or loan account number.')
    
    form = AuthenticationForm()
    return render(request, 'loans/unified_login.html', {'form': form})


def unified_logout(request):
    """
    Unified logout view that logs out user and redirects to home page
    """
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('lesedi_home')


def password_reset_request(request):
    """Request OTP for password reset"""
    if request.method == 'POST':
        username = request.POST.get('username')
        
        # Find user by username or email
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            try:
                user = User.objects.get(email=username)
            except User.DoesNotExist:
                messages.error(request, 'User not found. Please check your username or email.')
                return render(request, 'loans/password_reset_request.html')
        
        # Generate and send OTP
        otp = str(random.randint(100000, 999999))
        request.session['password_reset_otp'] = otp
        request.session['password_reset_user_id'] = user.id
        request.session['password_reset_expiry'] = 300  # 5 minutes
        
        # Send OTP via email
        subject = 'Password Reset OTP - Lesedi Cash'
        message = f'Your OTP for password reset is: {otp}\n\nThis OTP is valid for 5 minutes.\n\nIf you did not request this, please ignore this email.'
        
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )
            messages.success(request, f'OTP sent to {user.email}')
            return redirect('loans_auth:password_reset_verify')
        except Exception as e:
            messages.error(request, f'Failed to send OTP: {str(e)}')
    
    return render(request, 'loans/password_reset_request.html')


def password_reset_verify(request):
    """Verify OTP for password reset"""
    if request.method == 'POST':
        otp = request.POST.get('otp')
        
        stored_otp = request.session.get('password_reset_otp')
        expiry = request.session.get('password_reset_expiry')
        
        if not stored_otp:
            messages.error(request, 'OTP expired. Please request a new one.')
            return redirect('loans_auth:password_reset_request')
        
        if otp == stored_otp:
            messages.success(request, 'OTP verified. Please set your new password.')
            return redirect('loans_auth:password_reset_confirm')
        else:
            messages.error(request, 'Invalid OTP. Please try again.')
    
    return render(request, 'loans/password_reset_verify.html')


def password_reset_confirm(request):
    """Reset password after OTP verification"""
    if request.method == 'POST':
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'loans/password_reset_confirm.html')
        
        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
            return render(request, 'loans/password_reset_confirm.html')
        
        user_id = request.session.get('password_reset_user_id')
        if not user_id:
            messages.error(request, 'Session expired. Please start over.')
            return redirect('loans_auth:password_reset_request')
        
        try:
            user = User.objects.get(id=user_id)
            user.set_password(password)
            user.save()
            
            # Clear session
            del request.session['password_reset_otp']
            del request.session['password_reset_user_id']
            del request.session['password_reset_expiry']
            
            messages.success(request, 'Password reset successfully. Please login with your new password.')
            return redirect('loans_auth:unified_login')
        except User.DoesNotExist:
            messages.error(request, 'User not found.')
            return redirect('loans_auth:password_reset_request')
    
    return render(request, 'loans/password_reset_confirm.html')
