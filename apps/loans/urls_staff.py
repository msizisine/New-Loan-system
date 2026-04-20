from django.urls import path
from .views_staff import (
    staff_dashboard, loan_detail, superuser_dashboard, approve_application,
    reject_application, application_detail, application_list, loan_agreement,
    agreement_accepted, loan_quotation, mark_under_review, run_verification,
    loan_portfolio, add_staff_member, process_monthly_charges, disbursements,
    process_disbursement, disbursement_options, disbursement_manual,
    disbursement_integrator, disbursement_bulk
)
from .views_transactions import (
    loan_transactions, customer_transactions, transaction_summary,
    generate_loan_statement, export_transactions
)

app_name = 'loans_staff'

urlpatterns = [
    path('dashboard/', staff_dashboard, name='staff_dashboard'),
    path('superuser/', superuser_dashboard, name='superuser_dashboard'),
    path('add-staff/', add_staff_member, name='add_staff_member'),
    path('applications/', application_list, name='application_list'),
    path('application/<int:application_id>/', application_detail, name='application_detail'),
    path('application/<int:application_id>/verify/', run_verification, name='run_verification'),
    path('application/<int:application_id>/approve/', approve_application, name='approve_application'),
    path('application/<int:application_id>/reject/', reject_application, name='reject_application'),
    path('application/<int:application_id>/under-review/', mark_under_review, name='mark_under_review'),
    path('agreement/<int:application_id>/', loan_agreement, name='loan_agreement'),
    path('agreement/<int:application_id>/accepted/', agreement_accepted, name='agreement_accepted'),
    path('quotation/<int:application_id>/', loan_quotation, name='loan_quotation'),
    path('disbursements/', disbursements, name='disbursements'),
    path('disbursement/<int:application_id>/process/', process_disbursement, name='process_disbursement'),
    path('disbursement/options/', disbursement_options, name='disbursement_options'),
    path('disbursement/manual/', disbursement_manual, name='disbursement_manual'),
    path('disbursement/integrator/', disbursement_integrator, name='disbursement_integrator'),
    path('disbursement/bulk/', disbursement_bulk, name='disbursement_bulk'),
    path('portfolio/', loan_portfolio, name='loan_portfolio'),
    path('loan/<int:loan_id>/', loan_detail, name='loan_detail'),
    path('loan/<int:loan_id>/transactions/', loan_transactions, name='loan_transactions'),
    path('loan/<int:loan_id>/statement/', generate_loan_statement, name='generate_loan_statement'),
    path('customer/<int:customer_id>/transactions/', customer_transactions, name='customer_transactions'),
    path('transactions/', transaction_summary, name='transaction_summary'),
    path('export/', export_transactions, name='export_transactions'),
    path('loan/<int:loan_id>/export/', export_transactions, name='export_loan_transactions'),
    path('process-monthly-charges/', process_monthly_charges, name='process_monthly_charges'),
]
