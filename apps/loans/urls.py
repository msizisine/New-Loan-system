from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    LoanProductViewSet, LoanApplicationViewSet, LoanViewSet, LoanDocumentViewSet
)
from .views_disbursement import (
    disbursement_list, disbursement_detail, create_disbursement,
    process_disbursement, cancel_disbursement, upload_disbursement_proof,
    disbursement_dashboard, ajax_disbursement_stats, export_disbursements,
    ozow_webhook, check_payment_status
)
from .views_disbursement_api import disburse_loan_api
from .views_otp import send_otp, verify_otp
from apps.loans import urls_charges

router = DefaultRouter()
router.register(r'loan-products', LoanProductViewSet)
router.register(r'loan-applications', LoanApplicationViewSet)
router.register(r'loans', LoanViewSet)
router.register(r'loan-documents', LoanDocumentViewSet)

# Disbursement URL patterns
disbursement_patterns = [
    path('', disbursement_list, name='disbursement_list'),
    path('dashboard/', disbursement_dashboard, name='disbursement_dashboard'),
    path('create/<int:loan_id>/', create_disbursement, name='create_disbursement'),
    path('<int:disbursement_id>/', disbursement_detail, name='disbursement_detail'),
    path('<int:disbursement_id>/process/', process_disbursement, name='process_disbursement'),
    path('<int:disbursement_id>/cancel/', cancel_disbursement, name='cancel_disbursement'),
    path('<int:disbursement_id>/upload-proof/', upload_disbursement_proof, name='upload_disbursement_proof'),
    path('<int:disbursement_id>/check-status/', check_payment_status, name='check_payment_status'),
    path('stats/', ajax_disbursement_stats, name='ajax_disbursement_stats'),
    path('export/', export_disbursements, name='export_disbursements'),
    path('webhook/ozow/', ozow_webhook, name='ozow_webhook'),
]

# OTP API patterns
otp_patterns = [
    path('send/', send_otp, name='send_otp'),
    path('verify/', verify_otp, name='verify_otp'),
]

urlpatterns = [
    path('', include(router.urls)),
    path('disbursements/', include(disbursement_patterns)),
    path('charges/', include(urls_charges.urlpatterns)),
    path('otp/', include(otp_patterns)),
    path('loans/<int:loan_id>/disburse/', disburse_loan_api, name='disburse_loan_api'),
]
