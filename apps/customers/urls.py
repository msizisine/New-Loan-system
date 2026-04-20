from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CustomerViewSet, FICADocumentViewSet, CreditCheckViewSet, CustomerNoteViewSet
)

router = DefaultRouter()
router.register(r'customers', CustomerViewSet)
router.register(r'fica-documents', FICADocumentViewSet)
router.register(r'credit-checks', CreditCheckViewSet)
router.register(r'customer-notes', CustomerNoteViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
