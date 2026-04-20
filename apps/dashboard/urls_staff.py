from django.urls import path
from . import views_staff

app_name = 'dashboard'

urlpatterns = [
    path('login/', views_staff.staff_login, name='staff_login'),
    path('logout/', views_staff.staff_logout, name='staff_logout'),
    path('', views_staff.StaffDashboardView.as_view(), name='staff_dashboard'),
    path('applications/', views_staff.ApplicationManagementView.as_view(), name='applications'),
    path('update-status/', views_staff.update_application_status, name='update_status'),
    path('create-staff/', views_staff.create_staff_user, name='create_staff'),
]
