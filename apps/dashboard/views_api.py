"""
Root API view to display all available API endpoints
"""

from django.shortcuts import render
from django.urls import reverse
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
import json


def api_root_view(request):
    """
    Display a comprehensive overview of all available API endpoints
    """
    # Define all API endpoints with their descriptions
    api_endpoints = {
        'customers': {
            'name': 'Customer Management API',
            'description': 'Manage customer profiles, applications, and documents',
            'endpoints': [
                {
                    'path': '/api/customers/',
                    'method': 'GET',
                    'description': 'List all customers'
                },
                {
                    'path': '/api/customers/<int:pk>/',
                    'method': 'GET',
                    'description': 'Get customer details'
                },
                {
                    'path': '/api/customers/applications/',
                    'method': 'GET',
                    'description': 'List loan applications'
                },
                {
                    'path': '/api/customers/applications/<int:pk>/',
                    'method': 'GET',
                    'description': 'Get application details'
                },
                {
                    'path': '/api/customers/documents/',
                    'method': 'GET',
                    'description': 'List customer documents'
                }
            ]
        },
        'loans': {
            'name': 'Loan Management API',
            'description': 'Manage loan applications, approvals, and disbursements',
            'endpoints': [
                {
                    'path': '/api/loans/applications/',
                    'method': 'GET',
                    'description': 'List loan applications'
                },
                {
                    'path': '/api/loans/applications/',
                    'method': 'POST',
                    'description': 'Create new loan application'
                },
                {
                    'path': '/api/loans/applications/<int:pk>/',
                    'method': 'GET',
                    'description': 'Get application details'
                },
                {
                    'path': '/api/loans/applications/<int:pk>/approve/',
                    'method': 'POST',
                    'description': 'Approve loan application'
                },
                {
                    'path': '/api/loans/disbursements/',
                    'method': 'GET',
                    'description': 'List disbursements'
                },
                {
                    'path': '/api/loans/disbursements/',
                    'method': 'POST',
                    'description': 'Create new disbursement'
                }
            ]
        },
        'payments': {
            'name': 'Payment Processing API',
            'description': 'Manage payments, refunds, and payment schedules',
            'endpoints': [
                {
                    'path': '/api/payments/payment-methods/',
                    'method': 'GET',
                    'description': 'List payment methods'
                },
                {
                    'path': '/api/payments/payments/',
                    'method': 'GET',
                    'description': 'List payments'
                },
                {
                    'path': '/api/payments/payments/',
                    'method': 'POST',
                    'description': 'Create new payment'
                },
                {
                    'path': '/api/payments/disbursements/',
                    'method': 'GET',
                    'description': 'List disbursements'
                },
                {
                    'path': '/api/payments/refunds/',
                    'method': 'GET',
                    'description': 'List refunds'
                },
                {
                    'path': '/api/payments/payment-schedules/',
                    'method': 'GET',
                    'description': 'List payment schedules'
                }
            ]
        },
        'compliance': {
            'name': 'Compliance & Regulatory API',
            'description': 'Manage compliance reports, audits, and regulatory requirements',
            'endpoints': [
                {
                    'path': '/api/compliance/ncr-registrations/',
                    'method': 'GET',
                    'description': 'List NCR registrations'
                },
                {
                    'path': '/api/compliance/compliance-reports/',
                    'method': 'GET',
                    'description': 'List compliance reports'
                },
                {
                    'path': '/api/compliance/audit-logs/',
                    'method': 'GET',
                    'description': 'List audit logs'
                },
                {
                    'path': '/api/compliance/regulatory-alerts/',
                    'method': 'GET',
                    'description': 'List regulatory alerts'
                },
                {
                    'path': '/api/compliance/document-retention/',
                    'method': 'GET',
                    'description': 'List document retention records'
                },
                {
                    'path': '/api/compliance/compliance-checks/',
                    'method': 'GET',
                    'description': 'List compliance checks'
                }
            ]
        },
        'dashboard': {
            'name': 'Dashboard & Analytics API',
            'description': 'System analytics, statistics, and dashboard data',
            'endpoints': [
                {
                    'path': '/api/dashboard/statistics/',
                    'method': 'GET',
                    'description': 'Get system statistics'
                },
                {
                    'path': '/api/dashboard/user-stats/',
                    'method': 'GET',
                    'description': 'Get user statistics'
                },
                {
                    'path': '/api/dashboard/portfolio-summary/',
                    'method': 'GET',
                    'description': 'Get loan portfolio summary'
                }
            ]
        }
    }
    
    context = {
        'api_endpoints': api_endpoints,
        'title': 'API Documentation - South African Micro-Lending System'
    }
    
    return render(request, 'api/api_root.html', context)


@require_http_methods(["GET"])
def api_schema_json(request):
    """
    Return API schema as JSON for programmatic access
    """
    schema = {
        'title': 'South African Micro-Lending System API',
        'version': '1.0.0',
        'description': 'Complete API documentation for the micro-lending system',
        'base_url': request.build_absolute_uri('/api/'),
        'endpoints': {
            'customers': {
                'base_path': '/api/customers/',
                'description': 'Customer management endpoints'
            },
            'loans': {
                'base_path': '/api/loans/',
                'description': 'Loan management endpoints'
            },
            'payments': {
                'base_path': '/api/payments/',
                'description': 'Payment processing endpoints'
            },
            'compliance': {
                'base_path': '/api/compliance/',
                'description': 'Compliance and regulatory endpoints'
            },
            'dashboard': {
                'base_path': '/api/dashboard/',
                'description': 'Analytics and dashboard endpoints'
            }
        }
    }
    
    return JsonResponse(schema)
