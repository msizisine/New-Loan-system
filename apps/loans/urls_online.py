from django.urls import path
from . import views_online

app_name = 'loans_online'

urlpatterns = [
    path('apply/', views_online.LoanApplicationView.as_view(), name='loan_application'),
    path('success/', views_online.LoanApplicationSuccessView.as_view(), name='loan_application_success'),
    path('status/<str:account_number>/', views_online.ApplicationStatusView.as_view(), name='loan_application_status'),
    path('documents/<str:account_number>/', views_online.DocumentUploadView.as_view(), name='document_upload'),
    path('list/', views_online.ApplicationListView.as_view(), name='application_list'),
    path('check-affordability/', views_online.AffordabilityCheckView.as_view(), name='affordability_check'),
]
