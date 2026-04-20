from django.shortcuts import render
from django.views.generic import TemplateView
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
import json

class LesediHomeView(TemplateView):
    """Lesedi Cash home page"""
    template_name = 'lesedi_home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Lesedi Cash Advances - Your preferred loan partner'
        context['max_loan_amount'] = 50000  # Maximum loan amount
        context['min_loan_amount'] = 1000   # Minimum loan amount
        return context

class LesediAboutView(TemplateView):
    """About Lesedi Cash page"""
    template_name = 'lesedi_about.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'About Lesedi Cash - Your trusted loan partner'
        return context

class LesediContactView(TemplateView):
    """Contact Lesedi Cash page"""
    template_name = 'lesedi_contact.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Contact Lesedi Cash - Get in touch'
        context['phone'] = '078-735-8888'
        context['email'] = 'info@lesedicash.co.za'
        return context

@method_decorator(csrf_exempt, name='dispatch')
class LesediAffordabilityCheckView(View):
    """AJAX endpoint for real-time affordability checking"""
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            
            # Extract financial data
            net_pay = int(data.get('net_pay', 0))
            expenses = int(data.get('total_expenses', 0))
            loan_amount = int(data.get('required_loan', 0))
            loan_period = int(data.get('loan_period', 1))
            
            # Calculate affordability
            disposable_income = net_pay - expenses
            monthly_payment = loan_amount / loan_period
            
            # Check NCR guidelines
            affordable = True
            warnings = []
            
            if expenses > (net_pay * 0.6):
                affordable = False
                warnings.append('Total expenses exceed 60% of net income')
            
            if monthly_payment > (net_pay * 0.3):
                affordable = False
                warnings.append('Monthly payment exceeds 30% of net income')
            
            if disposable_income <= 0:
                affordable = False
                warnings.append('No disposable income available')
            
            if loan_amount > (net_pay * 3):
                warnings.append('Loan amount is high compared to income')
            
            response_data = {
                'affordable': affordable,
                'disposable_income': disposable_income,
                'affordability_ratio': (expenses / net_pay * 100) if net_pay > 0 else 100,
                'monthly_payment': monthly_payment,
                'warnings': warnings
            }
            
            return JsonResponse(response_data)
            
        except (ValueError, TypeError, json.JSONDecodeError):
            return JsonResponse({'error': 'Invalid data provided'}, status=400)
    
    def get(self, request):
        return JsonResponse({'error': 'Method not allowed'}, status=405)
