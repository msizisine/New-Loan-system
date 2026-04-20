from django.contrib.admin import AdminSite
from django.shortcuts import redirect
from django.urls import reverse


class StaffAdminSite(AdminSite):
    """
    Custom admin site that redirects staff users to the staff dashboard
    instead of the default Django admin interface
    """
    
    def login(self, request, extra_context=None):
        """
        Override login to redirect to staff dashboard for staff users
        """
        # Check if user is already authenticated
        if request.user.is_authenticated:
            if request.user.is_staff or request.user.is_superuser:
                return redirect('loans_staff:staff_dashboard')
            else:
                return redirect('/')
        
        # For non-authenticated users, redirect to unified login
        return redirect('loans_auth:unified_login')
    
    def index(self, request, extra_context=None):
        """
        Override index to redirect staff users to staff dashboard
        """
        if request.user.is_staff or request.user.is_superuser:
            return redirect('loans_staff:staff_dashboard')
        return super().index(request, extra_context)


# Create custom admin site instance
staff_admin_site = StaffAdminSite(name='staff_admin')
