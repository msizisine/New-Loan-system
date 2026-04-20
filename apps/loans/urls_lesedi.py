from django.urls import path
from . import views_lesedi

app_name = 'lesedi'

urlpatterns = [
    path('', views_lesedi.LesediHomeView.as_view(), name='lesedi_home'),
    path('about/', views_lesedi.LesediAboutView.as_view(), name='lesedi_about'),
    path('contact/', views_lesedi.LesediContactView.as_view(), name='lesedi_contact'),
    path('check-affordability/', views_lesedi.LesediAffordabilityCheckView.as_view(), name='lesedi_affordability_check'),
]
