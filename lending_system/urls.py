from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from django.shortcuts import redirect
from apps.dashboard.views_api import api_root_view, api_schema_json
from apps.loans.views_pages import (
    PersonalLoanView, CashAdvancesView, PayDayLoanView,
    AboutUsView, ContactView
)
from apps.loans.sitemaps import StaticViewSitemap, LoanProductSitemap

def admin_login_redirect(request):
    """Redirect admin login to unified login"""
    return redirect('loans_auth:unified_login')

# Sitemap configuration
sitemaps = {
    'static': StaticViewSitemap,
    'products': LoanProductSitemap,
}

urlpatterns = [
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    path('admin/login/', admin_login_redirect),
    path('admin/', include('apps.admin_panel.urls')),
    path('admin/django/', admin.site.urls),
    path('api/schema/', api_schema_json, name='api_schema'),
    path('api/', include('apps.customers.urls')),
    path('api/', include('apps.loans.urls')),
    path('api/', include('apps.payments.urls')),
    path('api/', include('apps.compliance.urls')),
    path('api/', include('apps.dashboard.urls')),
    path('api/', api_root_view, name='api_root'),
    path('loans/', include('apps.loans.urls_online')),
    path('customer/', include('apps.customers.urls_frontend')),
    path('staff/', include('apps.dashboard.urls_staff')),
    path('staff/loans/', include('apps.loans.urls_staff')),
    path('login/', include('apps.loans.urls_auth')),
    path('lesedi/', include('apps.loans.urls_lesedi')),
    path('account/', include('apps.loans.urls_unified')),
    # Static pages
    path('loan/personal-loan/', PersonalLoanView.as_view(), name='personal_loan'),
    path('loan/cash-advances/', CashAdvancesView.as_view(), name='cash_advances'),
    path('loan/pay-day-loan/', PayDayLoanView.as_view(), name='pay_day_loan'),
    path('about/', AboutUsView.as_view(), name='about_us'),
    path('contact/', ContactView.as_view(), name='contact'),
    path('', TemplateView.as_view(template_name='lesedi_home.html'), name='lesedi_home'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
    try:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns
    except ImportError:
        pass
