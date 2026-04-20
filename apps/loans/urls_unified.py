from django.urls import path
from . import views_unified
from apps.customers import views_frontend

app_name = 'loans'

urlpatterns = [
    path('login/', views_unified.unified_login, name='unified_login'),
    path('register/', views_frontend.customer_register, name='unified_register'),
    path('logout/', views_unified.unified_logout, name='unified_logout'),
    path('dashboard/', views_unified.unified_dashboard, name='unified_dashboard'),
    path('profile/', views_unified.get_user_profile, name='user_profile'),
    path('', views_unified.UnifiedHomeView.as_view(), name='unified_home'),
]
