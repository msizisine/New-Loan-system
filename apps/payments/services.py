"""
Repayment processing services for manual entry, CSV upload, and API connectors
"""

import csv
import io
import json
import requests
from datetime import datetime
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
from .models import (
    Payment, PaymentMethod, RepaymentSource, RepaymentBatch, 
    RepaymentImport, APIConnectorLog
)
from apps.loans.models import Loan


class RepaymentService:
    """Main service for processing repayments from different sources"""
    
    def process_manual_repayment(self, data, user):
        """Process manual repayment entry"""
        with transaction.atomic():
            # Create payment record
            payment = Payment.objects.create(
                loan=data['loan'],
                amount=data['amount'],
                payment_method=data['payment_method'],
                payment_date=data['payment_date'],
                reference_number=data.get('reference_number', ''),
                transaction_id=data.get('transaction_id', ''),
                payer_name=data.get('payer_name', ''),
                payer_reference=data.get('payer_reference', ''),
                notes=data.get('notes', ''),
                status='COMPLETED',
                processed_by=user,
                processed_at=timezone.now()
            )
            
            # Apply payment to loan
            payment.apply_payment()
            
            return payment
    
    def process_csv_upload(self, csv_file, source, user):
        """Process CSV upload of repayments"""
        try:
            # Create batch record
            batch = RepaymentBatch.objects.create(
                source=source,
                csv_file=csv_file,
                status='PROCESSING',
                processed_by=user,
                started_at=timezone.now()
            )
            
            # Read CSV file
            csv_file.seek(0)
            reader = csv.DictReader(io.StringIO(csv_file.read().decode('utf-8')))
            
            total_records = 0
            processed_records = 0
            failed_records = 0
            success_details = []
            error_details = []
            
            for row_number, row in enumerate(reader, 1):
                total_records += 1
                
                try:
                    # Validate required fields
                    if not row.get('amount') or not row.get('loan_id'):
                        raise ValueError("Missing required fields: amount, loan_id")
                    
                    # Find loan
                    try:
                        loan = Loan.objects.get(id=int(row['loan_id']))
                    except Loan.DoesNotExist:
                        raise ValueError(f"Loan {row['loan_id']} not found")
                    
                    # Find payment method
                    payment_method_name = row.get('payment_method', 'EFT')
                    payment_method, _ = PaymentMethod.objects.get_or_create(
                        name=payment_method_name,
                        defaults={'method_type': 'EFT', 'is_active': True}
                    )
                    
                    # Parse payment date
                    payment_date_str = row.get('payment_date', '')
                    if payment_date_str:
                        payment_date = datetime.strptime(payment_date_str, '%Y-%m-%d %H:%M:%S')
                    else:
                        payment_date = timezone.now()
                    
                    # Create repayment import record
                    import_record = RepaymentImport.objects.create(
                        batch=batch,
                        loan=loan,
                        amount=Decimal(row['amount']),
                        payment_date=payment_date,
                        reference_number=row.get('reference_number', ''),
                        transaction_id=row.get('transaction_id', ''),
                        payer_name=row.get('payer_name', ''),
                        payer_reference=row.get('payer_reference', ''),
                        payment_method=payment_method_name,
                        row_number=row_number,
                        status='PENDING'
                    )
                    
                    # Process the repayment
                    payment_data = {
                        'loan': loan,
                        'amount': Decimal(row['amount']),
                        'payment_method': payment_method,
                        'payment_date': payment_date,
                        'reference_number': row.get('reference_number', ''),
                        'transaction_id': row.get('transaction_id', ''),
                        'payer_name': row.get('payer_name', ''),
                        'payer_reference': row.get('payer_reference', ''),
                        'notes': f"Imported from CSV - Row {row_number}"
                    }
                    
                    payment = self.process_manual_repayment(payment_data, user)
                    
                    # Link import to payment
                    import_record.payment = payment
                    import_record.status = 'PROCESSED'
                    import_record.processed_at = timezone.now()
                    import_record.save()
                    
                    processed_records += 1
                    success_details.append({
                        'row': row_number,
                        'loan_id': loan.id,
                        'amount': str(row['amount']),
                        'payment_id': payment.id
                    })
                    
                except Exception as e:
                    failed_records += 1
                    error_details.append({
                        'row': row_number,
                        'error': str(e),
                        'data': dict(row)
                    })
                    
                    # Create failed import record
                    RepaymentImport.objects.create(
                        batch=batch,
                        loan=None,  # Loan might not exist
                        amount=Decimal(row.get('amount', 0)),
                        payment_date=timezone.now(),
                        reference_number=row.get('reference_number', ''),
                        transaction_id=row.get('transaction_id', ''),
                        payer_name=row.get('payer_name', ''),
                        payer_reference=row.get('payer_reference', ''),
                        payment_method=row.get('payment_method', ''),
                        row_number=row_number,
                        status='FAILED',
                        error_message=str(e)
                    )
            
            # Update batch status
            batch.total_records = total_records
            batch.processed_records = processed_records
            batch.failed_records = failed_records
            batch.status = 'COMPLETED' if failed_records == 0 else 'PARTIAL'
            batch.completed_at = timezone.now()
            batch.success_details = success_details
            batch.error_details = error_details
            batch.save()
            
            return batch
            
        except Exception as e:
            # Update batch with error
            if 'batch' in locals():
                batch.status = 'FAILED'
                batch.error_details = {'general_error': str(e)}
                batch.completed_at = timezone.now()
                batch.save()
            
            raise Exception(f"CSV processing failed: {str(e)}")
    
    def test_api_connection(self, source):
        """Test API connection for a repayment source"""
        try:
            credentials = source.get_credentials()
            headers = json.loads(source.api_headers) if source.api_headers else {}
            
            # Make test request
            response = requests.get(
                source.api_endpoint,
                headers=headers,
                timeout=30
            )
            
            return {
                'success': response.status_code == 200,
                'status_code': response.status_code,
                'response': response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text,
                'error': None if response.status_code == 200 else f"HTTP {response.status_code}"
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'status_code': None
            }
    
    def sync_api_repayments(self, source, user):
        """Sync repayments from API connector"""
        try:
            credentials = source.get_credentials()
            headers = json.loads(source.api_headers) if source.api_headers else {}
            mapping = json.loads(source.api_mapping) if source.api_mapping else {}
            
            # Create batch record
            batch = RepaymentBatch.objects.create(
                source=source,
                status='PROCESSING',
                processed_by=user,
                started_at=timezone.now()
            )
            
            # Fetch repayments from API
            response = requests.get(
                f"{source.api_endpoint}/repayments",
                headers=headers,
                params={'since': source.last_sync.isoformat() if source.last_sync else None}
            )
            
            if response.status_code != 200:
                raise Exception(f"API request failed: {response.status_code}")
            
            api_data = response.json()
            repayments_data = api_data.get('repayments', [])
            
            total_records = len(repayments_data)
            processed_records = 0
            failed_records = 0
            success_details = []
            error_details = []
            
            for repayment_data in repayments_data:
                try:
                    # Map API fields to our model fields
                    amount = Decimal(str(repayment_data.get(mapping.get('amount', 'amount'), 0)))
                    reference = repayment_data.get(mapping.get('reference', 'reference'), '')
                    transaction_id = repayment_data.get(mapping.get('transaction_id', 'transaction_id'), '')
                    payer_name = repayment_data.get(mapping.get('payer_name', 'payer_name'), '')
                    payment_method = repayment_data.get(mapping.get('payment_method', 'payment_method'), 'EFT')
                    
                    # Find loan by reference or create logic to match
                    loan_id = repayment_data.get(mapping.get('loan_id', 'loan_id'))
                    if loan_id:
                        loan = Loan.objects.get(id=loan_id)
                    else:
                        # Try to find by customer name or other criteria
                        raise ValueError("Cannot determine loan for repayment")
                    
                    # Parse payment date
                    payment_date_str = repayment_data.get(mapping.get('date', 'date'))
                    if payment_date_str:
                        payment_date = datetime.fromisoformat(payment_date_str.replace('Z', '+00:00'))
                    else:
                        payment_date = timezone.now()
                    
                    # Create import record
                    import_record = RepaymentImport.objects.create(
                        batch=batch,
                        loan=loan,
                        amount=amount,
                        payment_date=payment_date,
                        reference_number=reference,
                        transaction_id=transaction_id,
                        payer_name=payer_name,
                        payment_method=payment_method,
                        status='PENDING'
                    )
                    
                    # Process the repayment
                    payment_data_dict = {
                        'loan': loan,
                        'amount': amount,
                        'payment_method': payment_method,
                        'payment_date': payment_date,
                        'reference_number': reference,
                        'transaction_id': transaction_id,
                        'payer_name': payer_name,
                        'notes': f"Imported from {source.name} API"
                    }
                    
                    payment = self.process_manual_repayment(payment_data_dict, user)
                    
                    # Link import to payment
                    import_record.payment = payment
                    import_record.status = 'PROCESSED'
                    import_record.processed_at = timezone.now()
                    import_record.save()
                    
                    processed_records += 1
                    success_details.append({
                        'reference': reference,
                        'amount': str(amount),
                        'payment_id': payment.id
                    })
                    
                except Exception as e:
                    failed_records += 1
                    error_details.append({
                        'reference': repayment_data.get('reference', 'unknown'),
                        'error': str(e),
                        'data': repayment_data
                    })
            
            # Update source last sync
            source.last_sync = timezone.now()
            source.save()
            
            # Update batch status
            batch.total_records = total_records
            batch.processed_records = processed_records
            batch.failed_records = failed_records
            batch.status = 'COMPLETED' if failed_records == 0 else 'PARTIAL'
            batch.completed_at = timezone.now()
            batch.success_details = success_details
            batch.error_details = error_details
            batch.save()
            
            # Log the sync
            APIConnectorLog.objects.create(
                source=source,
                action_type='SYNC',
                request_data={'since': source.last_sync.isoformat() if source.last_sync else None},
                response_data={'total_repayments': total_records},
                success=failed_records == 0,
                repayments_found=total_records,
                repayments_processed=processed_records,
                status_code=200
            )
            
            return batch if processed_records > 0 else None
            
        except Exception as e:
            # Log the error
            APIConnectorLog.objects.create(
                source=source,
                action_type='ERROR',
                request_data={},
                response_data={'error': str(e)},
                success=False,
                error_message=str(e)
            )
            
            # Update batch with error
            if 'batch' in locals():
                batch.status = 'FAILED'
                batch.error_details = {'general_error': str(e)}
                batch.completed_at = timezone.now()
                batch.save()
            
            raise Exception(f"API sync failed: {str(e)}")
    
    def validate_repayment_data(self, data, source_type='manual'):
        """Validate repayment data based on source type"""
        errors = []
        
        # Common validations
        if not data.get('amount') or Decimal(data['amount']) <= 0:
            errors.append('Amount must be greater than 0')
        
        if source_type == 'csv':
            # CSV-specific validations
            required_fields = ['amount', 'loan_id']
            for field in required_fields:
                if not data.get(field):
                    errors.append(f'Missing required field: {field}')
        
        elif source_type == 'api':
            # API-specific validations
            if not data.get('reference'):
                errors.append('Reference number is required for API repayments')
        
        return errors
    
    def get_repayment_summary(self, loan_id=None, date_from=None, date_to=None):
        """Get repayment summary for dashboard"""
        query = Payment.objects.all()
        
        if loan_id:
            query = query.filter(loan_id=loan_id)
        
        if date_from:
            query = query.filter(payment_date__date__gte=date_from)
        
        if date_to:
            query = query.filter(payment_date__date__lte=date_to)
        
        repayments = query.select_related('loan', 'loan__customer', 'payment_method')
        
        summary = {
            'total_count': repayments.count(),
            'total_amount': repayments.aggregate(total=models.Sum('amount'))['total'] or 0,
            'by_status': {},
            'by_method': {},
            'recent': repayments.order_by('-payment_date')[:10]
        }
        
        # Group by status
        for status, label in Payment.STATUS_CHOICES:
            count = repayments.filter(status=status).count()
            amount = repayments.filter(status=status).aggregate(total=models.Sum('amount'))['total'] or 0
            summary['by_status'][status] = {
                'label': label,
                'count': count,
                'amount': amount
            }
        
        # Group by method
        for payment_method in PaymentMethod.objects.filter(is_active=True):
            method_repayments = repayments.filter(payment_method=payment_method)
            count = method_repayments.count()
            amount = method_repayments.aggregate(total=models.Sum('amount'))['total'] or 0
            summary['by_method'][payment_method.name] = {
                'count': count,
                'amount': amount
            }
        
        return summary
