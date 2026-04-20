from django.shortcuts import redirect
from django.urls import reverse
from django.conf import settings


class StaffLoginRedirectMiddleware:
    """
    Middleware to redirect staff users from /admin/ to staff dashboard
    """
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        # Check if user is accessing admin login or admin index
        if request.path in ['/admin/', '/admin/login/'] and request.user.is_authenticated:
            if request.user.is_staff or request.user.is_superuser:
                # Redirect staff users to staff dashboard
                return redirect('loans_staff:staff_dashboard')
        
        return response
