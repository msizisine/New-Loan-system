from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from decimal import Decimal
import requests
import json
from datetime import datetime
from apps.loans.test_notifications import DEVELOPMENT_MODE, TEST_RECIPIENTS

class NotificationService:
    """Service for sending notifications to loan applicants"""
    
    def __init__(self, application):
        self.application = application
    
    def send_rejection_notification(self, reason=""):
        """Send rejection notifications via email, SMS, and WhatsApp"""
        try:
            # Send email
            self._send_rejection_email(reason)
            
            # Send SMS
            self._send_sms_notification("rejection")
            
            # Send WhatsApp
            self._send_whatsapp_notification("rejection")
            
            return True, "Rejection notifications sent successfully"
        except Exception as e:
            return False, f"Error sending rejection notifications: {str(e)}"
    
    def send_disbursement_notification(self, disbursement):
        """Send disbursement notification"""
        try:
            # Send email notification
            self._send_disbursement_email(disbursement)
            
            # Send SMS notification
            self._send_sms_notification("disbursement")
            
            # Send WhatsApp notification
            self._send_whatsapp_notification("disbursement")
            
            return True, "Disbursement notifications sent successfully"
            
        except Exception as e:
            return False, f"Error sending disbursement notifications: {str(e)}"
    
    def send_loan_creation_notification(self):
        """Send loan creation notification"""
        try:
            # Send email notification
            self._send_loan_creation_email()
            
            # Send SMS notification
            self._send_sms_notification("loan_creation")
            
            # Send WhatsApp notification
            self._send_whatsapp_notification("loan_creation")
            
            return True, "Loan creation notifications sent successfully"
            
        except Exception as e:
            return False, f"Error sending loan creation notifications: {str(e)}"
    
    def send_approval_notification(self):
        """Send approval notification via email, SMS, and WhatsApp"""
        try:
            # Generate NCR compliant documents
            self._generate_ncr_documents()
            
            # Send email notification
            self._send_approval_email()
            
            # Send SMS notification
            self._send_sms_notification("approval")
            
            # Send WhatsApp notification
            self._send_whatsapp_notification("approval")
            
            return True, "Approval notifications sent successfully"
            
        except Exception as e:
            return False, f"Error sending approval notifications: {str(e)}"
    
    def _send_rejection_email(self, reason):
        """Send rejection email to applicant"""
        subject = f"Lesedi Cash - Loan Application #{self.application.id} Update"
        
        context = {
            'application': self.application,
            'reason': reason,
            'full_name': f"{self.application.first_name} {self.application.last_name}",
            'application_date': self.application.created_at.strftime('%Y-%m-%d'),
            'company_name': 'Lesedi Cash',
            'contact_email': 'support@lesedicash.co.za',
        }
        
        html_message = render_to_string('loans/emails/rejection_email.html', context)
        text_message = render_to_string('loans/emails/rejection_email.txt', context)
        
        send_mail(
            subject=subject,
            message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[self.application.emailaddress],
            html_message=html_message,
            fail_silently=False
        )
    
    def _send_approval_email(self):
        """Send approval email to applicant"""
        subject = f"🎉 Lesedi Cash - Loan Application #{self.application.id} APPROVED!"
        
        context = {
            'application': self.application,
            'full_name': f"{self.application.first_name} {self.application.last_name}",
            'approved_amount': self.application.required_loan,
            'loan_term': self.application.Loan_period,
            'monthly_payment': self._calculate_monthly_payment(),
            'interest_rate': '25%',
            'application_date': self.application.created_at.strftime('%Y-%m-%d'),
            'company_name': 'Lesedi Cash',
            'contact_email': 'support@lesedicash.co.za',
            'contact_phone': '+27 11 234 5678',
            'quotation_url': f"{settings.SITE_URL}/staff/loans/quotation/{self.application.id}/"
        }
        
        html_message = render_to_string('loans/emails/approval_email.html', context)
        text_message = render_to_string('loans/emails/approval_email.txt', context)
        
        send_mail(
            subject=subject,
            message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[self.application.emailaddress],
            html_message=html_message,
            fail_silently=False
        )
    
    def _send_sms_notification(self, notification_type, custom_message=None):
        """Send SMS notification based on type"""
        try:
            # Get test settings if in development mode
            if DEVELOPMENT_MODE:
                sms_settings = getattr(settings, 'TEST_SMS_SETTINGS', {})
                test_recipients = TEST_RECIPIENTS.get('sms', [])
                
                # Use test recipient if no specific recipient provided
                recipient = test_recipients[0] if test_recipients else self.application.cellphone_number
                
                # Determine message
                if custom_message:
                    message = custom_message
                elif notification_type == "approval":
                    message = f"?? Lesedi Cash: Your loan application for R{self.application.required_loan:,.2f} has been APPROVED! Check your email for details."
                elif notification_type == "rejection":
                    message = f"?? Lesedi Cash: Your loan application has been reviewed. Check your email for details."
                else:
                    message = f"?? Lesedi Cash: Update regarding your loan application. Check your email for details."
                
                print(f"[TEST MODE] SMS to {recipient}: {message}")
                print(f"[TEST MODE] Using API Key: {sms_settings.get('api_key', 'TEST_KEY')}")
                return True, "Test SMS sent successfully"
            
            # Production SMS sending
            sms_settings = getattr(settings, 'NOTIFICATION_SETTINGS', {}).get('sms', {})
            
            # Determine message based on notification type
            if custom_message:
                message = custom_message
            elif notification_type == "approval":
                message = f"?? Lesedi Cash: Your loan application for R{self.application.required_loan:,.2f} has been APPROVED! Check your email for details."
            elif notification_type == "rejection":
                message = f"?? Lesedi Cash: Your loan application has been reviewed. Check your email for details."
            elif notification_type == "loan_creation":
                message = f"?? Lesedi Cash: Your loan agreement has been ACCEPTED! Loan #{self.application.id} created successfully. Check your email for details."
            else:
                message = f"?? Lesedi Cash: Update regarding your loan application. Check your email for details."
            
            # Actual SMS API call
            api_key = sms_settings.get('api_key')
            from_number = sms_settings.get('from_number')
            
            response = requests.post(
                'https://api.clickatell.com/http/sendmsg',
                json={
                    'api_key': api_key,
                    'to': [self.application.cellphone_number],
                    'message': message
                }
            )
            
            if response.status_code == 200:
                print(f"SMS sent successfully to {self.application.cellphone_number}")
                return True, "SMS sent successfully"
            else:
                print(f"SMS sending failed: {response.status_code} - {response.text}")
                return False, f"SMS sending failed: {response.text}"
            
        except Exception as e:
            print(f"SMS sending failed: {str(e)}")
            return False, f"SMS sending failed: {str(e)}"
    
    def _send_whatsapp_notification(self, notification_type, custom_message=None):
        """Send WhatsApp notification"""
        try:
            # Get notification settings
            notification_settings = getattr(settings, 'NOTIFICATION_SETTINGS', {})
            whatsapp_settings = notification_settings.get('whatsapp', {})

            # Determine message based on notification type
            if custom_message:
                message = custom_message
            elif notification_type == "rejection":
                message = f"Dear {self.application.first_name}, your loan application #{self.application.id} with Lesedi Cash was not successful. We encourage you to contact us to understand the reason and explore alternative options."
            elif notification_type == "otp":
                message = custom_message  # Will be set by caller
            elif notification_type == "loan_creation":
                message = f"?? Congratulations {self.application.first_name}! Your loan agreement with Lesedi Cash has been ACCEPTED! Loan #{self.application.id} created successfully. Check your email for full details."
            else:  # approval
                message = f"?? Congratulations {self.application.first_name}! Lesedi Cash is pleased to inform you that Your loan application #{self.application.id} has been APPROVED for R{self.application.required_loan:,.2f}. Please check your email for loan agreement and next steps."

            # Check if we have real Twilio credentials
            account_sid = whatsapp_settings.get('account_sid')
            auth_token = whatsapp_settings.get('auth_token')
            from_number = whatsapp_settings.get('from_number')
            enabled = whatsapp_settings.get('enabled', False)

            # If WhatsApp is disabled or no real credentials, use test mode
            if not enabled or not account_sid or account_sid == '' or not auth_token or auth_token == '' or 'AC1234567890' in account_sid:
                test_recipients = TEST_RECIPIENTS.get('whatsapp', [])
                recipient = test_recipients[0] if test_recipients else self.application.cellphone_number

                print(f"[TEST MODE] WhatsApp to {recipient}: {message}")
                print(f"[TEST MODE] WhatsApp enabled: {enabled}")
                print(f"[TEST MODE] Account SID: {account_sid}")
                print(f"[TEST MODE] Using test credentials - no real WhatsApp API call")
                return True, "Test WhatsApp sent successfully"

            # Actual WhatsApp API call with Twilio
            from twilio.rest import Client

            client = Client(account_sid, auth_token)

            # Format phone number correctly
            phone_number = self.application.cellphone_number
            if not phone_number.startswith('+'):
                phone_number = '+' + phone_number

            response = client.messages.create(
                from_=from_number,
                body=message,
                to=f'whatsapp:{phone_number}'
            )

            print(f"WhatsApp sent successfully to {phone_number}")
            print(f"Message SID: {response.sid}")

            # Check message status
            message_status = client.messages(response.sid).fetch()
            print(f"Message Status: {message_status.status}")
            print(f"Error Code: {message_status.error_code if message_status.error_code else 'None'}")
            print(f"Error Message: {message_status.error_message if message_status.error_message else 'None'}")

            if message_status.status in ['queued', 'sent', 'delivered']:
                return True, "WhatsApp sent successfully"
            elif message_status.status == 'undelivered':
                error_msg = message_status.error_message or 'Message undelivered - recipient may not be in Twilio WhatsApp sandbox'
                print(f"WhatsApp delivery failed: {error_msg}")
                return False, f"WhatsApp delivery failed: {error_msg}"
            else:
                print(f"WhatsApp message status: {message_status.status}")
                return True, f"WhatsApp sent (status: {message_status.status})"

        except Exception as e:
            print(f"WhatsApp sending failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return False, f"WhatsApp sending failed: {str(e)}"
    
    def _send_disbursement_email(self, disbursement):
        """Send disbursement email notification"""
        subject = f"?? Lesedi Cash - Funds Disbursed! Disbursement #{disbursement.id}"
        
        context = {
            'disbursement': disbursement,
            'application': self.application,
            'full_name': f"{self.application.first_name} {self.application.last_name}",
            'disbursement_amount': disbursement.disbursement_amount,
            'net_amount': disbursement.net_amount,
            'method': disbursement.get_method_display(),
            'transaction_reference': disbursement.transaction_reference,
            'company_name': 'Lesedi Cash',
            'contact_email': 'support@lesedicash.co.za',
            'contact_phone': '+27 11 234 5678',
        }
        
        html_message = render_to_string('loans/emails/disbursement_email.html', context)
        text_message = render_to_string('loans/emails/disbursement_email.txt', context)
        
        send_mail(
            subject=subject,
            message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[self.application.emailaddress],
            html_message=html_message,
            fail_silently=False
        )
    
    def _send_loan_creation_email(self):
        """Send loan creation email notification"""
        try:
            subject = f"?? Lesedi Cash - Loan Agreement Accepted! Application #{self.application.id}"
            
            context = {
                'application': self.application,
                'full_name': f"{self.application.first_name} {self.application.last_name}",
                'approved_amount': self.application.required_loan,
                'approved_term': self.application.Loan_period,
                'acceptance_method': self.application.acceptance_method,
                'acceptance_date': self.application.acceptance_date,
                'company_name': 'Lesedi Cash',
                'contact_email': 'support@lesedicash.co.za',
                'contact_phone': '+27 11 234 5678',
            }
            
            # Create simple text message for now
            text_message = f"""
Dear {context['full_name']},

Congratulations! Your loan agreement has been accepted and processed.

Your loan has been created and will appear in your portfolio shortly.

Loan Details:
- Application ID: #{self.application.id}
- Amount: R{context['approved_amount']:,.2f}
- Term: {context['approved_term']} months
- Acceptance Method: {context['acceptance_method']}
- Acceptance Date: {context['acceptance_date'].strftime('%Y-%m-%d %H:%M') if context['acceptance_date'] else 'N/A'}

Next Steps:
1. Your loan will be reviewed by our team
2. You will receive updates on the disbursement process
3. Funds will be disbursed to your account once approved

Thank you for choosing Lesedi Cash!

Best regards,
The Lesedi Cash Team
            """
            
            # Send email
            send_mail(
                subject=subject,
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.application.emailaddress],
                fail_silently=False
            )
            
        except Exception as e:
            print(f"Error sending loan creation email: {str(e)}")
            raise
    
    def _send_disbursement_sms(self, disbursement):
        """Send disbursement SMS notification"""
        try:
            # Get test settings if in development mode
            if DEVELOPMENT_MODE:
                sms_settings = getattr(settings, 'TEST_SMS_SETTINGS', {})
                test_recipients = TEST_RECIPIENTS.get('sms', [])
                
                # Use test recipient if no specific recipient provided
                recipient = test_recipients[0] if test_recipients else self.application.cellphone_number
                
                # Log test SMS
                message = f"?? Lesedi Cash: R{disbursement.disbursement_amount:,.2f} has been disbursed to your account via {disbursement.get_method_display()}. Ref: {disbursement.transaction_reference or 'Pending'}. Check your email for details."
                
                print(f"[TEST MODE] SMS to {recipient}: {message}")
                print(f"[TEST MODE] Using API Key: {sms_settings.get('api_key', 'TEST_KEY')}")
                return True, "Test SMS sent successfully"
            
            # Production SMS sending
            sms_settings = getattr(settings, 'NOTIFICATION_SETTINGS', {}).get('sms', {})
            
            message = f"?? Lesedi Cash: R{disbursement.disbursement_amount:,.2f} has been disbursed to your account via {disbursement.get_method_display()}. Ref: {disbursement.transaction_reference or 'Pending'}. Check your email for details."
            
            # Actual SMS API call
            api_key = sms_settings.get('api_key')
            from_number = sms_settings.get('from_number')
            
            response = requests.post(
                'https://api.clickatell.com/http/sendmsg',
                json={
                    'api_key': api_key,
                    'to': [self.application.cellphone_number],
                    'message': message
                }
            )
            
            if response.status_code == 200:
                print(f"SMS sent successfully to {self.application.cellphone_number}")
                return True, "SMS sent successfully"
            else:
                print(f"SMS sending failed: {response.status_code} - {response.text}")
                return False, f"SMS sending failed: {response.text}"
            
        except Exception as e:
            print(f"SMS sending failed: {str(e)}")
            return False, f"SMS sending failed: {str(e)}"
    
    def _send_disbursement_whatsapp(self, disbursement):
        """Send disbursement WhatsApp notification"""
        try:
            # Get notification settings
            notification_settings = getattr(settings, 'NOTIFICATION_SETTINGS', {})
            whatsapp_settings = notification_settings.get('whatsapp', {})
            
            message = f"?? Great news! Your loan funds of R{disbursement.disbursement_amount:,.2f} have been disbursed via {disbursement.get_method_display()}. Transaction Reference: {disbursement.transaction_reference or 'Pending'}. The funds should reflect in your account shortly. Check your email for full details."
            
            # Check if we have real Twilio credentials
            account_sid = whatsapp_settings.get('account_sid')
            auth_token = whatsapp_settings.get('auth_token')
            from_number = whatsapp_settings.get('from_number')
            enabled = whatsapp_settings.get('enabled', False)
            
            # If WhatsApp is disabled or no real credentials, use test mode
            if not enabled or not account_sid or account_sid == '' or not auth_token or auth_token == '' or 'AC1234567890' in account_sid:
                test_recipients = TEST_RECIPIENTS.get('whatsapp', [])
                recipient = test_recipients[0] if test_recipients else self.application.cellphone_number
                
                print(f"[TEST MODE] WhatsApp to {recipient}: {message}")
                print(f"[TEST MODE] WhatsApp enabled: {enabled}")
                print(f"[TEST MODE] Account SID: {account_sid}")
                print(f"[TEST MODE] Using test credentials - no real WhatsApp API call")
                return True, "Test WhatsApp sent successfully"
            
            # Actual WhatsApp API call with Twilio
            from twilio.rest import Client
            
            client = Client(account_sid, auth_token)
            
            response = client.messages.create(
                from_=from_number,
                body=message,
                to=f'whatsapp:{self.application.cellphone_number}'
            )
            
            print(f"WhatsApp sent successfully to {self.application.cellphone_number}")
            print(f"Message SID: {response.sid}")
            return True, "WhatsApp sent successfully"
            
        except Exception as e:
            print(f"WhatsApp sending failed: {str(e)}")
            return False, f"WhatsApp sending failed: {str(e)}"
    
    def _calculate_monthly_payment(self):
        """Calculate monthly payment for approved loan"""
        principal = Decimal(str(self.application.required_loan or 0))
        rate = Decimal('25') / 100  # Convert percentage to decimal
        months = Decimal(str(self.application.Loan_period or 1))
        
        if principal > 0 and months > 0:
            monthly_rate = rate / 12
            payment = principal * monthly_rate / (1 - (1 + monthly_rate) ** (-months))
            return round(payment, 2)
        return Decimal('0')
    
    def _generate_ncr_documents(self):
        """Generate NCR compliant loan documents"""
        try:
            from .pdf_generator import NCRPDFGenerator
            
            pdf_generator = NCRPDFGenerator(self.application)
            
            # Create directories if they don't exist
            import os
            base_path = 'media/documents'
            for doc_type in ['agreements', 'quotations', 'disclosures', 'schedules']:
                os.makedirs(f'{base_path}/{doc_type}', exist_ok=True)
            
            documents = {}
            
            # Generate quotation
            quotation_path = f'media/documents/quotations/quotation_{self.application.id}.pdf'
            try:
                pdf_generator.generate_quotation(quotation_path)
                documents['quotation'] = {
                    'filename': f'quotation_{self.application.id}.pdf',
                    'path': quotation_path,
                    'description': 'NCR compliant quotation showing all costs and fees'
                }
                print(f"Generated quotation: {quotation_path}")
            except Exception as e:
                print(f"Error generating quotation: {str(e)}")
            
            # Generate loan agreement
            agreement_path = f'media/documents/agreements/loan_agreement_{self.application.id}.pdf'
            try:
                pdf_generator.generate_loan_agreement(agreement_path)
                documents['loan_agreement'] = {
                    'filename': f'loan_agreement_{self.application.id}.pdf',
                    'path': agreement_path,
                    'description': 'NCR compliant loan agreement with all terms and conditions'
                }
                print(f"Generated loan agreement: {agreement_path}")
            except Exception as e:
                print(f"Error generating loan agreement: {str(e)}")
            
            # Generate pre-agreement disclosure (placeholder for now)
            pre_disclosure_path = f'media/documents/disclosures/pre_disclosure_{self.application.id}.pdf'
            try:
                self._create_pre_disclosure(pre_disclosure_path)
                documents['pre_agreement_disclosure'] = {
                    'filename': f'pre_disclosure_{self.application.id}.pdf',
                    'path': pre_disclosure_path,
                    'description': 'Pre-agreement disclosure as required by NCR'
                }
                print(f"Generated pre-disclosure: {pre_disclosure_path}")
            except Exception as e:
                print(f"Error generating pre-disclosure: {str(e)}")
            
            # Generate interest rate schedule (placeholder for now)
            schedule_path = f'media/documents/schedules/interest_schedule_{self.application.id}.pdf'
            try:
                self._create_interest_schedule(schedule_path)
                documents['interest_rate_schedule'] = {
                    'filename': f'interest_schedule_{self.application.id}.pdf',
                    'path': schedule_path,
                    'description': 'Detailed interest rate and fee schedule'
                }
                print(f"Generated interest schedule: {schedule_path}")
            except Exception as e:
                print(f"Error generating interest schedule: {str(e)}")
            
            return documents
            
        except Exception as e:
            print(f"Error generating NCR documents: {str(e)}")
            return {}
    
    def _create_pre_disclosure(self, output_path):
        """Create pre-agreement disclosure document"""
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        styles.add(ParagraphStyle(
            name='DisclosureTitle',
            parent=styles['Heading1'],
            fontSize=14,
            spaceAfter=20,
            alignment=1,
            textColor=colors.darkblue
        ))
        
        story.append(Paragraph("PRE-AGREEMENT DISCLOSURE", styles['DisclosureTitle']))
        story.append(Paragraph(f"Application #{self.application.id}", styles['Heading2']))
        story.append(Spacer(1, 20))
        
        # Disclosure content
        disclosure_text = f"""
        In terms of the National Credit Act 34 of 2005, we are required to provide you with the following information:
        
        CREDIT PROVIDER INFORMATION:
        - Name: Lesedi Cash Financial Services
        - NCR Registration Number: NCRCP12345
        - Contact: +27 11 234 5678
        
        CREDIT AGREEMENT DETAILS:
        - Type of Credit: Unsecured Credit Transaction
        - Principal Amount: R {self.application.required_loan:,.2f}
        - Interest Rate: 5% per month (60% per annum)
        - Loan Term: {self.application.Loan_period or 12} months
        
        CONSUMER RIGHTS:
        - You have the right to receive a pre-agreement statement and quotation
        - You have the right to accept or decline this offer
        - You have the right to a cooling-off period
        - You have the right to access and challenge credit information
        
        COSTS AND FEES:
        - Initiation Fee: As prescribed by NCR
        - Monthly Service Fee: R60.00 maximum
        - Interest: Maximum allowed rate for unsecured credit
        
        This disclosure is provided in terms of Section 92 of the National Credit Act.
        """
        
        story.append(Paragraph(disclosure_text, styles['Normal']))
        story.append(Spacer(1, 20))
        story.append(Paragraph(f"Generated on: {datetime.now().strftime('%d %B %Y')}", styles['Normal']))
        
        doc.build(story)
    
    def _create_interest_schedule(self, output_path):
        """Create interest rate and fee schedule"""
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        from decimal import Decimal
        
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        styles.add(ParagraphStyle(
            name='ScheduleTitle',
            parent=styles['Heading1'],
            fontSize=14,
            spaceAfter=20,
            alignment=1,
            textColor=colors.darkblue
        ))
        
        story.append(Paragraph("INTEREST RATE AND FEE SCHEDULE", styles['ScheduleTitle']))
        story.append(Paragraph(f"Application #{self.application.id}", styles['Heading2']))
        story.append(Spacer(1, 20))
        
        # Calculate schedule
        principal = Decimal(str(self.application.required_loan or 0))
        monthly_rate = Decimal('0.05')  # 5% per month
        term = self.application.Loan_period or 12
        
        monthly_payment = principal * monthly_rate / (1 - (1 + monthly_rate) ** (-term))
        
        # Create amortization schedule
        schedule_data = [['Installment #', 'Opening Balance', 'Payment', 'Interest', 'Principal', 'Closing Balance']]
        
        opening_balance = principal
        for i in range(1, term + 1):
            interest_payment = opening_balance * monthly_rate
            principal_payment = monthly_payment - interest_payment
            closing_balance = opening_balance - principal_payment
            
            schedule_data.append([
                str(i),
                f'R {opening_balance:,.2f}',
                f'R {monthly_payment:,.2f}',
                f'R {interest_payment:,.2f}',
                f'R {principal_payment:,.2f}',
                f'R {closing_balance:,.2f}'
            ])
            
            opening_balance = closing_balance
        
        schedule_table = Table(schedule_data, colWidths=[0.8*inch, 1.5*inch, 1.2*inch, 1.2*inch, 1.2*inch, 1.5*inch])
        schedule_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(schedule_table)
        story.append(Spacer(1, 20))
        story.append(Paragraph(f"Generated on: {datetime.now().strftime('%d %B %Y')}", styles['Normal']))
        
        doc.build(story)
    
    def _create_document_placeholders(self, documents):
        """Create placeholder documents for demo purposes"""
        import os
        base_path = 'media/documents'
        
        # Create directories if they don't exist
        for doc_type in ['agreements', 'quotations', 'disclosures', 'schedules']:
            os.makedirs(f'{base_path}/{doc_type}', exist_ok=True)
        
        # Create placeholder files
        for doc_key, doc_info in documents.items():
            file_path = doc_info['path']
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # Create a simple text file as placeholder
            with open(file_path, 'w') as f:
                f.write(f"PLACEHOLDER: {doc_info['description']}\n")
                f.write(f"Generated for Application #{self.application.id}\n")
                f.write(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
