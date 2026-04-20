"""
PDF generation service for NCR compliant loan documents
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from decimal import Decimal
from datetime import datetime
import os


class NCRPDFGenerator:
    """Generate NCR compliant PDF documents for loan applications"""
    
    def __init__(self, application):
        self.application = application
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom styles for NCR documents"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='NCRTitle',
            parent=self.styles['Heading1'],
            fontSize=16,
            spaceAfter=20,
            alignment=1,  # Center
            textColor=colors.darkblue
        ))
        
        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='NCRSubtitle',
            parent=self.styles['Heading2'],
            fontSize=12,
            spaceAfter=12,
            textColor=colors.black
        ))
        
        # Normal style with smaller spacing
        self.styles.add(ParagraphStyle(
            name='NCRNormal',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=6,
            leading=12
        ))
    
    def generate_quotation(self, output_path):
        """Generate NCR compliant loan quotation"""
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        story = []
        
        # Header
        story.append(Paragraph("LESEDI CASH FINANCIAL SERVICES", self.styles['NCRTitle']))
        story.append(Paragraph("NCR COMPLIANT LOAN QUOTATION", self.styles['NCRSubtitle']))
        story.append(Spacer(1, 20))
        
        # Application Details
        story.append(Paragraph("APPLICATION DETAILS", self.styles['NCRSubtitle']))
        
        applicant_data = [
            ['Application Number:', f'#{self.application.id}'],
            ['Account Number:', self.application.account_number],
            ['Applicant Name:', f"{self.application.title} {self.application.first_name} {self.application.last_name}"],
            ['ID Number:', self.application.id_number],
            ['Contact Number:', self.application.cellphone_number],
            ['Email Address:', self.application.emailaddress],
            ['Application Date:', self.application.created_at.strftime('%d %B %Y')],
        ]
        
        applicant_table = Table(applicant_data, colWidths=[2*inch, 4*inch])
        applicant_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(applicant_table)
        story.append(Spacer(1, 20))
        
        # Loan Details
        story.append(Paragraph("LOAN DETAILS", self.styles['NCRSubtitle']))
        
        # Calculate loan details using NCR compliance
        from .ncr_utils import NCRCompliance
        
        loan_amount = Decimal(str(self.application.required_loan or 0))
        loan_term = self.application.Loan_period or 12
        interest_rate = Decimal('5.0')  # Default 5% per month for demo
        
        loan_summary = NCRCompliance.generate_loan_summary(
            loan_amount, interest_rate, loan_term,
            getattr(self.application, 'net_pay', None),
            getattr(self.application, 'total_expenses', None)
        )
        
        loan_data = [
            ['Principal Amount:', f'R {loan_amount:,.2f}'],
            ['Interest Rate:', f'{interest_rate}% per month ({interest_rate * 12}% per annum)'],
            ['Loan Term:', f'{loan_term} months'],
            ['Monthly Installment:', f'R {loan_summary["monthly_installment"]:,.2f}'],
            ['Initiation Fee:', f'R {loan_summary["initiation_fee"]:,.2f}'],
            ['Monthly Service Fee:', f'R {loan_summary["monthly_service_fee"]:,.2f}'],
            ['Total Interest:', f'R {loan_summary["total_interest"]:,.2f}'],
            ['Total Cost of Credit:', f'R {loan_summary["total_cost_of_credit"]:,.2f}'],
            ['Total Repayment Amount:', f'R {loan_summary["total_repayment"]:,.2f}'],
        ]
        
        loan_table = Table(loan_data, colWidths=[2.5*inch, 3.5*inch])
        loan_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(loan_table)
        story.append(Spacer(1, 20))
        
        # NCR Compliance Notice
        story.append(Paragraph("NCR COMPLIANCE NOTICE", self.styles['NCRSubtitle']))
        
        ncr_notice = """
        This quotation is provided in terms of the National Credit Act 34 of 2005. 
        The credit provider is registered with the National Credit Regulator (NCR). 
        You have the right to accept or decline this quotation. This quotation is 
        valid for 5 business days from the date of issue.
        
        By accepting this quotation, you agree to the terms and conditions outlined 
        in the loan agreement. You are entitled to a pre-agreement statement and 
        a quotation before entering into any credit agreement.
        """
        
        story.append(Paragraph(ncr_notice, self.styles['NCRNormal']))
        story.append(Spacer(1, 20))
        
        # Contact Information
        story.append(Paragraph("CONTACT INFORMATION", self.styles['NCRSubtitle']))
        
        contact_data = [
            ['Company:', 'Lesedi Cash Financial Services'],
            ['NCR Registration Number:', 'NCRCP12345'],
            ['Physical Address:', '123 Main Street, Johannesburg, 2000'],
            ['Postal Address:', 'PO Box 12345, Johannesburg, 2000'],
            ['Phone:', '+27 11 234 5678'],
            ['Email:', 'support@lesedicash.co.za'],
            ['Website:', 'www.lesedicash.co.za'],
        ]
        
        contact_table = Table(contact_data, colWidths=[2*inch, 4*inch])
        contact_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(contact_table)
        story.append(Spacer(1, 20))
        
        # Signature section
        story.append(Paragraph("ACCEPTANCE OF QUOTATION", self.styles['NCRSubtitle']))
        story.append(Paragraph("""
        I, the undersigned, hereby acknowledge receipt of this quotation and 
        understand that I am under no obligation to accept this offer. I confirm 
        that I have read and understood all the terms and conditions contained herein.
        """, self.styles['NCRNormal']))
        
        story.append(Spacer(1, 30))
        
        signature_data = [
            ['Applicant Signature:', '_______________________________'],
            ['Date:', '_______________________________'],
        ]
        
        signature_table = Table(signature_data, colWidths=[2*inch, 4*inch])
        signature_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ]))
        
        story.append(signature_table)
        
        # Footer
        story.append(Spacer(1, 20))
        story.append(Paragraph(f"Generated on: {datetime.now().strftime('%d %B %Y at %H:%M')}", self.styles['NCRNormal']))
        story.append(Paragraph("This is a computer-generated document and requires no signature.", self.styles['NCRNormal']))
        
        # Build PDF
        doc.build(story)
        return output_path
    
    def generate_loan_agreement(self, output_path):
        """Generate NCR compliant loan agreement"""
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        story = []
        
        # Header
        story.append(Paragraph("LESEDI CASH FINANCIAL SERVICES", self.styles['NCRTitle']))
        story.append(Paragraph("LOAN AGREEMENT", self.styles['NCRSubtitle']))
        story.append(Spacer(1, 20))
        
        # Agreement content
        agreement_text = f"""
        This Loan Agreement is entered into on {datetime.now().strftime('%d %B %Y')} 
        between Lesedi Cash Financial Services (hereinafter "the Lender") and 
        {self.application.title} {self.application.first_name} {self.application.last_name} 
        (hereinafter "the Borrower").
        
        1. LOAN AMOUNT
        The Lender agrees to lend the Borrower the sum of R {self.application.required_loan:,.2f}
        
        2. INTEREST RATE
        The loan will bear interest at 5% per month, calculated on the outstanding balance.
        
        3. REPAYMENT TERMS
        The loan shall be repayable over {self.application.Loan_period or 12} months 
        in equal monthly installments.
        
        4. NCR COMPLIANCE
        This agreement is subject to the National Credit Act 34 of 2005. The Borrower 
        acknowledges receipt of the pre-agreement statement and quotation.
        
        5. DEFAULT
        In the event of default, the Lender shall be entitled to exercise all rights 
        and remedies available under law.
        
        6. JURISDICTION
        This agreement shall be governed by the laws of South Africa.
        """
        
        story.append(Paragraph(agreement_text, self.styles['NCRNormal']))
        
        # Build PDF
        doc.build(story)
        return output_path
