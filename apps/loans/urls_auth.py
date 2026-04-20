from django.urls import path
from . import views_auth

app_name = 'loans_auth'

urlpatterns = [
    path('login/', views_auth.unified_login, name='unified_login'),
    path('logout/', views_auth.unified_logout, name='unified_logout'),
    path('password-reset/', views_auth.password_reset_request, name='password_reset_request'),
    path('password-reset/verify/', views_auth.password_reset_verify, name='password_reset_verify'),
    path('password-reset/confirm/', views_auth.password_reset_confirm, name='password_reset_confirm'),
]
