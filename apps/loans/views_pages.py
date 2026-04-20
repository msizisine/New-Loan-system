from django.shortcuts import render
from django.views.generic import TemplateView


class PersonalLoanView(TemplateView):
    """Personal Loan page"""
    template_name = 'pages/personal_loan.html'


class CashAdvancesView(TemplateView):
    """Cash Advances page"""
    template_name = 'pages/cash_advances.html'


class PayDayLoanView(TemplateView):
    """Pay Day Loan page"""
    template_name = 'pages/pay_day_loan.html'


class AboutUsView(TemplateView):
    """About Us page"""
    template_name = 'pages/about_us.html'


class ContactView(TemplateView):
    """Contact page"""
    template_name = 'pages/contact.html'
