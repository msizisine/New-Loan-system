"""
Services for loan transaction management and PDF statement generation
"""

from django.db.models import Q, Sum, Count
from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal
import logging

from .models import Loan, LoanDisbursement
from apps.payments.models import Payment, PaymentSchedule
from apps.loans.models_charges import MonthlyCharge
from apps.customers.models import Customer

logger = logging.getLogger(__name__)


class TransactionService:
    """Service for managing loan transactions and statements"""
    
    def get_loan_transactions(self, loan_id, transaction_type=None, date_from=None, date_to=None):
        """Get all transactions for a loan"""
        try:
            loan = Loan.objects.get(id=loan_id)
            
            transactions = []
            
            # Get loan disbursements
            disbursements = LoanDisbursement.objects.filter(loan=loan)
            if date_from:
                disbursements = disbursements.filter(created_at__date__gte=date_from)
            if date_to:
                disbursements = disbursements.filter(created_at__date__lte=date_to)
            
            for disbursement in disbursements:
                disbursement_date = disbursement.created_at.date() if hasattr(disbursement.created_at, 'date') else disbursement.created_at
                transactions.append({
                    'type': 'DISBURSEMENT',
                    'date': disbursement_date,
                    'description': f'Loan Disbursement - {disbursement.get_method_display()}',
                    'reference': disbursement.transaction_reference or f'DIS{disbursement.id:06d}',
                    'amount': disbursement.disbursement_amount,
                    'balance_after': self._calculate_balance_after_transaction(loan, disbursement.created_at),
                    'status': disbursement.get_status_display(),
                    'created_at': disbursement.created_at,
                    'details': {
                        'method': disbursement.get_method_display(),
                        'bank_account': disbursement.bank_account_number,
                        'processed_by': disbursement.processed_by.get_full_name() if disbursement.processed_by else None
                    }
                })
            
            # Get payments
            payments = Payment.objects.filter(loan=loan)
            if date_from:
                payments = payments.filter(payment_date__gte=date_from)
            if date_to:
                payments = payments.filter(payment_date__lte=date_to)
            
            for payment in payments:
                payment_date = payment.payment_date.date() if hasattr(payment.payment_date, 'date') else payment.payment_date
                transactions.append({
                    'type': 'PAYMENT',
                    'date': payment_date,
                    'description': f'Payment - {payment.payment_method.name if payment.payment_method else "Unknown"}',
                    'reference': payment.reference_number,
                    'amount': -payment.amount,  # Negative for payments (money out)
                    'balance_after': self._calculate_balance_after_transaction(loan, payment.payment_date),
                    'status': payment.get_status_display(),
                    'created_at': payment.payment_date,
                    'details': {
                        'payment_method': payment.payment_method.name if payment.payment_method else None,
                        'processed_by': payment.processed_by.get_full_name() if payment.processed_by else None,
                        'notes': payment.notes
                    }
                })
            
            # Get charges
            charges = MonthlyCharge.objects.filter(loan=loan)
            if date_from:
                charges = charges.filter(charge_date__gte=date_from)
            if date_to:
                charges = charges.filter(charge_date__lte=date_to)
            
            for charge in charges:
                charge_date = charge.applied_date.date() if charge.applied_date and hasattr(charge.applied_date, 'date') else (charge.applied_date if charge.applied_date else charge.charge_date)
                transactions.append({
                        'type': 'CHARGE',
                        'date': charge_date,
                        'description': f'{charge.get_charge_type_display()} - {charge.period_start} to {charge.period_end}',
                        'reference': charge.reference_number,
                        'amount': charge.charge_amount,  # Positive for charges (money in)
                        'balance_after': self._calculate_balance_after_transaction(loan, charge.applied_date if charge.applied_date else charge.charge_date),
                        'status': charge.get_status_display(),
                        'created_at': charge.created_at,
                        'details': {
                            'charge_type': charge.get_charge_type_display(),
                            'period_start': charge.period_start,
                            'period_end': charge.period_end,
                            'applied_by': charge.applied_by.get_full_name() if charge.applied_by else None
                        }
                    })
            
            # Filter by transaction type if specified
            if transaction_type:
                transactions = [t for t in transactions if t['type'] == transaction_type]
            
            # Sort by date
            transactions.sort(key=lambda x: x['date'])
            
            return {
                'success': True,
                'loan': loan,
                'transactions': transactions,
                'summary': self._calculate_transaction_summary(transactions)
            }
            
        except Loan.DoesNotExist:
            return {
                'success': False,
                'error': 'Loan not found'
            }
        except Exception as e:
            logger.error(f"Error getting loan transactions: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _calculate_balance_after_transaction(self, loan, transaction_date):
        """Calculate loan balance after a specific transaction date"""
        # This is a simplified calculation - in production, you'd want to track balance changes
        total_disbursed = LoanDisbursement.objects.filter(
            loan=loan, 
            completed_at__date__lte=transaction_date
        ).aggregate(total=Sum('disbursement_amount'))['total'] or Decimal('0')
        
        total_payments = Payment.objects.filter(
            loan=loan, 
            payment_date__lte=transaction_date,
            status='COMPLETED'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        
        total_charges = MonthlyCharge.objects.filter(
            loan=loan,
            charge_date__lte=transaction_date
        ).aggregate(total=Sum('charge_amount'))['total'] or Decimal('0')
        
        return total_disbursed + total_charges - total_payments
    
    def _calculate_transaction_summary(self, transactions):
        """Calculate summary statistics for transactions"""
        if not transactions:
            return {
                'total_transactions': 0,
                'total_disbursed': Decimal('0'),
                'total_paid': Decimal('0'),
                'total_charges': Decimal('0'),
                'current_balance': Decimal('0')
            }
        
        total_disbursed = sum(t['amount'] for t in transactions if t['type'] == 'DISBURSEMENT' and t['amount'] > 0)
        total_paid = sum(abs(t['amount']) for t in transactions if t['type'] == 'PAYMENT' and t['amount'] < 0)
        total_charges = sum(t['amount'] for t in transactions if t['type'] == 'CHARGE' and t['amount'] > 0)
        
        # Current balance is calculated from the last transaction
        current_balance = transactions[-1]['balance_after'] if transactions else Decimal('0')
        
        return {
            'total_transactions': len(transactions),
            'total_disbursed': total_disbursed,
            'total_paid': total_paid,
            'total_charges': total_charges,
            'current_balance': current_balance
        }
    
    def generate_statement_data(self, loan_id, date_from=None, date_to=None):
        """Generate data for loan statement"""
        try:
            loan = Loan.objects.get(id=loan_id)
            
            # Set default date range if not provided
            if not date_from:
                date_from = loan.created_at.date()
            if not date_to:
                date_to = timezone.now().date()
            
            # Get transactions
            result = self.get_loan_transactions(loan_id, date_from=date_from, date_to=date_to)
            
            if not result['success']:
                return result
            
            # Get loan details
            loan_details = {
                'loan_number': f"LN{loan.id:06d}",
                'customer_name': loan.customer.full_name,
                'customer_id_number': loan.customer.south_african_id,
                'customer_address': loan.customer.physical_address,
                'customer_phone': loan.customer.contact_number,
                'customer_email': loan.customer.email_address,
                'loan_amount': loan.principal_amount,
                'interest_rate': loan.interest_rate,
                'term_months': loan.term_months,
                'monthly_payment': loan.monthly_payment,
                'initiation_fee': loan.initiation_fee,
                'service_fee': loan.monthly_service_fee,
                'loan_status': loan.get_status_display(),
                'created_date': loan.created_at.date(),
                'disbursement_date': loan.disbursement_date,
                'first_payment_date': loan.first_payment_date,
                'maturity_date': loan.maturity_date,
                'total_loan_amount': loan.total_loan_amount
            }
            
            # Calculate statement period
            statement_period = {
                'from_date': date_from,
                'to_date': date_to,
                'generated_date': timezone.now().date(),
                'statement_number': f"ST{timezone.now().strftime('%Y%m%d')}{loan.id:04d}"
            }
            
            return {
                'success': True,
                'loan_details': loan_details,
                'statement_period': statement_period,
                'transactions': result['transactions'],
                'summary': result['summary']
            }
            
        except Loan.DoesNotExist:
            return {
                'success': False,
                'error': 'Loan not found'
            }
        except Exception as e:
            logger.error(f"Error generating statement data: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }


class PDFStatementService:
    """Service for generating PDF statements"""
    
    def generate_loan_statement_pdf(self, loan_id, date_from=None, date_to=None):
        """Generate PDF statement for a loan"""
        try:
            from io import BytesIO
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.lib import colors
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
            
            # Get statement data
            transaction_service = TransactionService()
            statement_data = transaction_service.generate_statement_data(loan_id, date_from, date_to)
            
            if not statement_data['success']:
                return {
                    'success': False,
                    'error': statement_data['error']
                }
            
            # Create PDF buffer
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4)
            
            # Get styles
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=TA_CENTER,
                textColor=colors.darkblue
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=16,
                spaceAfter=12,
                textColor=colors.darkblue
            )
            
            # Build story
            story = []
            
            # Title
            story.append(Paragraph("LOAN STATEMENT", title_style))
            story.append(Spacer(1, 20))
            
            # Statement period
            story.append(Paragraph(f"Statement Number: {statement_data['statement_period']['statement_number']}", styles['Normal']))
            story.append(Paragraph(f"Period: {statement_data['statement_period']['from_date']} to {statement_data['statement_period']['to_date']}", styles['Normal']))
            story.append(Paragraph(f"Generated: {statement_data['statement_period']['generated_date']}", styles['Normal']))
            story.append(Spacer(1, 20))
            
            # Customer and Loan Details
            loan_details = statement_data['loan_details']
            
            # Customer details table
            customer_data = [
                ['Customer Details:', ''],
                ['Name:', loan_details['customer_name']],
                ['ID Number:', loan_details['customer_id_number']],
                ['Address:', loan_details['customer_address']],
                ['Phone:', loan_details['customer_phone']],
                ['Email:', loan_details['customer_email']]
            ]
            
            customer_table = Table(customer_data, colWidths=[2*inch, 4.5*inch])
            customer_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, 0), colors.lightblue),
                ('TEXTCOLOR', (0, 0), (0, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('WORDWRAP', (0, 1), (-1, -1), 'WORDWRAP'),
            ]))
            
            story.append(customer_table)
            story.append(Spacer(1, 20))
            
            # Loan details table
            loan_data = [
                ['Loan Details:', ''],
                ['Loan Number:', loan_details['loan_number']],
                ['Loan Amount:', f"R{loan_details['loan_amount']:.2f}"],
                ['Interest Rate:', f"{loan_details['interest_rate']}% p.a."],
                ['Term:', f"{loan_details['term_months']} months"],
                ['Monthly Payment:', f"R{loan_details['monthly_payment']:.2f}"],
                ['Initiation Fee:', f"R{loan_details['initiation_fee']:.2f}"],
                ['Service Fee:', f"R{loan_details['service_fee']:.2f}"],
                ['Status:', loan_details['loan_status']],
                ['Current Balance:', f"R{statement_data['summary']['current_balance']:.2f}"]
            ]
            
            loan_table = Table(loan_data, colWidths=[2*inch, 4*inch])
            loan_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, 0), colors.lightblue),
                ('TEXTCOLOR', (0, 0), (0, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            
            story.append(loan_table)
            story.append(Spacer(1, 20))
            
            # Transactions
            story.append(Paragraph("Transaction History", heading_style))
            
            if statement_data['transactions']:
                # Transaction table headers
                transaction_data = [['Date', 'Type', 'Description', 'Reference', 'Amount', 'Balance']]
                
                # Add transactions
                for transaction in statement_data['transactions']:
                    amount_str = f"R{abs(transaction['amount']):.2f}"
                    if transaction['amount'] < 0:
                        amount_str = f"({amount_str})"
                    
                    transaction_data.append([
                        transaction['date'].strftime('%Y-%m-%d'),
                        transaction['type'],
                        transaction['description'],
                        transaction['reference'],
                        amount_str,
                        f"R{transaction['balance_after']:.2f}"
                    ])
                
                # Create transaction table
                transaction_table = Table(transaction_data, colWidths=[1*inch, 1*inch, 3*inch, 1.2*inch, 0.9*inch, 1*inch])
                transaction_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('WORDWRAP', (2, 1), (2, -1), 'WORDWRAP'),
                    ('ALIGN', (2, 1), (2, -1), 'LEFT'),
                ]))
                
                story.append(transaction_table)
            else:
                story.append(Paragraph("No transactions found for this period.", styles['Normal']))
            
            story.append(Spacer(1, 20))
            
            # Summary
            story.append(Paragraph("Summary", heading_style))
            
            summary = statement_data['summary']
            summary_data = [
                ['Total Transactions:', str(summary['total_transactions'])],
                ['Total Disbursed:', f"R{summary['total_disbursed']:.2f}"],
                ['Total Paid:', f"R{summary['total_paid']:.2f}"],
                ['Total Charges:', f"R{summary['total_charges']:.2f}"],
                ['Current Balance:', f"R{summary['current_balance']:.2f}"]
            ]
            
            summary_table = Table(summary_data, colWidths=[2.5*inch, 4*inch])
            summary_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            
            story.append(summary_table)
            story.append(Spacer(1, 30))
            
            # Footer
            story.append(Paragraph("This is an official statement from Lesedi Cash Financial Services", styles['Normal']))
            story.append(Paragraph("For inquiries, please contact our customer service department", styles['Normal']))
            
            # Build PDF
            doc.build(story)
            
            # Get PDF value
            buffer.seek(0)
            pdf_value = buffer.getvalue()
            buffer.close()
            
            return {
                'success': True,
                'pdf_content': pdf_value,
                'filename': f"loan_statement_{loan_id}_{statement_data['statement_period']['generated_date']}.pdf"
            }
            
        except Exception as e:
            logger.error(f"Error generating PDF statement: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
