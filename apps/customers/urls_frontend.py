from django.urls import path
from . import views_frontend
from . import views_statements

app_name = 'customers_frontend'

urlpatterns = [
    path('login/', views_frontend.customer_login, name='customer_login'),
    path('register/', views_frontend.customer_register, name='customer_register'),
    path('dashboard/', views_frontend.CustomerDashboardView.as_view(), name='customer_dashboard'),
    path('applications/', views_frontend.ApplicationListView.as_view(), name='customer_applications'),
    path('documents/', views_frontend.DocumentUploadView.as_view(), name='customer_documents'),
    path('profile/', views_frontend.ProfileView.as_view(), name='customer_profile'),
    path('support/', views_frontend.SupportView.as_view(), name='customer_support'),
    path('upload-document/', views_frontend.upload_document, name='upload_document'),
    path('update-profile/', views_frontend.update_profile, name='update_profile'),
    path('download-statement/', views_statements.download_customer_statement, name='download_statement'),
]
