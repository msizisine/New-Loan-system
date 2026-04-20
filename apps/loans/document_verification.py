import re
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal
import os
from django.conf import settings

class DocumentVerificationService:
    """Service for verifying loan application documents and calculating affordability"""
    
    def __init__(self, application):
        self.application = application
        self.verification_results = {}
    
    def verify_id_document(self):
        """Verify ID document against captured data"""
        result = {
            'status': 'pending',
            'issues': [],
            'confidence_score': 0,
            'document_analysis': {}
        }
        
        # Check ID number format (South African ID)
        id_number = str(self.application.id_number)
        if len(id_number) != 13:
            result['issues'].append('ID number must be 13 digits')
            result['confidence_score'] -= 30
        
        # Validate ID number checksum
        if not self._validate_sa_id_checksum(id_number):
            result['issues'].append('Invalid ID number checksum')
            result['confidence_score'] -= 40
        
        # Check date of birth from ID
        try:
            year = int(id_number[0:2])
            month = int(id_number[2:4])
            day = int(id_number[4:6])
            
            # Handle Y2K for IDs
            if year >= 0 and year <= 99:
                current_year = datetime.now().year % 100
                if year <= current_year:
                    year += 2000
                else:
                    year += 1900
            
            birth_date = datetime(year, month, day)
            age = (datetime.now() - birth_date).days / 365.25
            
            if age < 18:
                result['issues'].append('Applicant must be 18 years or older')
                result['confidence_score'] -= 50
            elif age > 65:
                result['issues'].append('Applicant age exceeds maximum lending age')
                result['confidence_score'] -= 25
            
            result['document_analysis']['calculated_age'] = int(age)
            result['document_analysis']['birth_date'] = birth_date.strftime('%Y-%m-%d')
                
        except ValueError:
            result['issues'].append('Invalid date in ID number')
            result['confidence_score'] -= 30
        
        # Check citizenship (8th digit = 0 for SA citizens)
        if id_number[8] != '0':
            result['issues'].append('Non-South African citizen detected')
            result['confidence_score'] -= 20
        
        # Verify ID document content if uploaded
        if self.application.support_doc:
            id_verification = self._verify_id_document_content()
            result['document_analysis'].update(id_verification)
        
        # Determine overall status
        if result['confidence_score'] >= 80:
            result['status'] = 'verified'
        elif result['confidence_score'] >= 50:
            result['status'] = 'needs_review'
        else:
            result['status'] = 'failed'
        
        result['confidence_score'] = max(0, result['confidence_score'])
        return result
    
    def _validate_sa_id_checksum(self, id_number):
        """Validate South African ID number checksum using Luhn algorithm"""
        if len(id_number) != 13 or not id_number.isdigit():
            return False
        
        # Apply Luhn algorithm
        total = 0
        for i, digit in enumerate(id_number):
            d = int(digit)
            if i % 2 == 0:  # Even position (0-based)
                d = d * 2
                if d > 9:
                    d = d - 9
            total += d
        
        return total % 10 == 0
    
    def _verify_id_document_content(self):
        """Verify the content of uploaded ID document matches application data"""
        result = {
            'name_match': False,
            'id_number_match': False,
            'document_type': 'unknown',
            'confidence_score': 0
        }
        
        try:
            # In a real implementation, this would use OCR to extract text from the ID document
            # For demo, we'll simulate the verification process
            
            # Check if document file exists and is accessible
            if self.application.support_doc and hasattr(self.application.support_doc, 'path'):
                doc_path = self.application.support_doc.path
                if os.path.exists(doc_path):
                    # Simulate OCR extraction
                    extracted_data = self._simulate_id_ocr_extraction()
                    
                    # Verify name matches
                    app_name = f"{self.application.first_name} {self.application.last_name}".lower()
                    extracted_name = extracted_data.get('name', '').lower()
                    
                    if app_name in extracted_name or extracted_name in app_name:
                        result['name_match'] = True
                        result['confidence_score'] += 40
                    else:
                        result['confidence_score'] -= 30
                    
                    # Verify ID number matches
                    if extracted_data.get('id_number') == self.application.id_number:
                        result['id_number_match'] = True
                        result['confidence_score'] += 40
                    else:
                        result['confidence_score'] -= 40
                    
                    # Determine document type
                    if 'south african' in extracted_data.get('document_type', '').lower():
                        result['document_type'] = 'sa_id_book'
                        result['confidence_score'] += 20
                    elif 'smart' in extracted_data.get('document_type', '').lower():
                        result['document_type'] = 'smart_id_card'
                        result['confidence_score'] += 20
                    else:
                        result['confidence_score'] -= 10
                        
        except Exception as e:
            print(f"Error verifying ID document content: {str(e)}")
            result['confidence_score'] -= 20
        
        return result
    
    def _simulate_id_ocr_extraction(self):
        """Simulate OCR extraction from ID document for demo purposes"""
        # In real implementation, this would use OCR libraries like Tesseract or cloud services
        # For demo, return simulated data with some variance
        
        import random
        
        # Base data from application
        base_name = f"{self.application.title} {self.application.first_name} {self.application.last_name}"
        base_id = self.application.id_number
        
        # Simulate OCR accuracy (90% chance of correct extraction)
        if random.random() < 0.9:
            return {
                'name': base_name,
                'id_number': base_id,
                'document_type': 'South African ID Book',
                'confidence': 0.95
            }
        else:
            # Simulate OCR errors
            return {
                'name': base_name[:-2] + 'XX',  # Slightly incorrect name
                'id_number': base_id[:-2] + 'XX',  # Slightly incorrect ID
                'document_type': 'South African ID Book',
                'confidence': 0.75
            }
    
    def verify_bank_statements(self):
        """Verify bank statements for authenticity"""
        result = {
            'status': 'pending',
            'issues': [],
            'confidence_score': 0,
            'statement_analysis': {}
        }
        
        if not self.application.support_doc3:
            result['issues'].append('No bank statements uploaded')
            result['status'] = 'failed'
            return result
        
        # Enhanced bank statement verification
        try:
            # Verify document type is actually a bank statement
            doc_verification = self._verify_bank_statement_document()
            result['statement_analysis']['document_verification'] = doc_verification
            result['confidence_score'] += doc_verification['confidence_score']
            
            if not doc_verification['is_bank_statement']:
                result['issues'].append('Uploaded document is not a valid bank statement')
                result['confidence_score'] -= 50
            
            # Check income consistency
            declared_income = Decimal(str(self.application.gross_pay or 0))
            if declared_income > 0:
                # Enhanced income verification from statements
                verified_income = self._extract_income_from_statements_enhanced()
                
                if verified_income:
                    income_variance = abs(declared_income - verified_income) / declared_income * 100
                    if income_variance > 20:
                        result['issues'].append(f'Declared income differs by {income_variance:.1f}% from bank statements')
                        result['confidence_score'] -= 30
                    elif income_variance > 10:
                        result['issues'].append(f'Minor income variance of {income_variance:.1f}% detected')
                        result['confidence_score'] -= 15
                    else:
                        result['confidence_score'] += 20  # Bonus for good match
                    
                    result['statement_analysis']['verified_income'] = verified_income
                    result['statement_analysis']['declared_income'] = declared_income
                    result['statement_analysis']['variance_percentage'] = income_variance
                else:
                    result['issues'].append('Unable to verify income from bank statements')
                    result['confidence_score'] -= 40
            else:
                result['issues'].append('No income declared')
                result['confidence_score'] -= 50
            
            # Enhanced pattern analysis
            pattern_analysis = self._analyze_transaction_patterns()
            result['statement_analysis']['transaction_patterns'] = pattern_analysis
            
            if not pattern_analysis['regular_income']:
                result['issues'].append('Irregular income pattern detected')
                result['confidence_score'] -= 25
            else:
                result['confidence_score'] += 15
            
            # Check for red flags
            red_flags = self._check_statement_red_flags()
            if red_flags:
                result['issues'].extend(red_flags)
                result['confidence_score'] -= len(red_flags) * 10
                
        except Exception as e:
            print(f"Error verifying bank statements: {str(e)}")
            result['issues'].append('Error processing bank statements')
            result['confidence_score'] -= 30
        
        # Determine overall status
        if result['confidence_score'] >= 75:
            result['status'] = 'verified'
        elif result['confidence_score'] >= 50:
            result['status'] = 'needs_review'
        else:
            result['status'] = 'failed'
        
        result['confidence_score'] = max(0, result['confidence_score'])
        return result
    
    def _verify_bank_statement_document(self):
        """Verify that uploaded document is actually a bank statement"""
        result = {
            'is_bank_statement': False,
            'bank_name': 'unknown',
            'statement_period': 'unknown',
            'confidence_score': 0
        }
        
        try:
            if self.application.support_doc3 and hasattr(self.application.support_doc3, 'path'):
                doc_path = self.application.support_doc3.path
                if os.path.exists(doc_path):
                    # Simulate document type verification
                    # In real implementation, this would:
                    # 1. Check file type and structure
                    # 2. Look for bank logos and branding
                    # 3. Verify statement format and required fields
                    # 4. Check for typical bank statement elements
                    
                    import random
                    doc_analysis = self._simulate_document_analysis()
                    
                    result['is_bank_statement'] = doc_analysis.get('is_bank_statement', False)
                    result['bank_name'] = doc_analysis.get('bank_name', 'unknown')
                    result['statement_period'] = doc_analysis.get('period', 'unknown')
                    result['confidence_score'] = doc_analysis.get('confidence', 0)
                    
        except Exception as e:
            print(f"Error verifying bank statement document: {str(e)}")
            result['confidence_score'] = 0
        
        return result
    
    def _simulate_document_analysis(self):
        """Simulate document analysis for demo purposes"""
        import random
        
        # Simulate different document types with probabilities
        doc_type = random.choices(
            ['bank_statement', 'payslip', 'other', 'fake_statement'],
            weights=[0.7, 0.15, 0.1, 0.05]
        )[0]
        
        banks = ['Standard Bank', 'First National Bank', 'Absa Bank', 'Nedbank', 'Capitec Bank']
        
        if doc_type == 'bank_statement':
            return {
                'is_bank_statement': True,
                'bank_name': random.choice(banks),
                'period': f'{random.randint(1,3)} months',
                'confidence': random.uniform(0.8, 0.95)
            }
        elif doc_type == 'payslip':
            return {
                'is_bank_statement': False,
                'document_type': 'payslip',
                'confidence': 0.6
            }
        else:
            return {
                'is_bank_statement': False,
                'document_type': 'unknown',
                'confidence': 0.2
            }
    
    def _extract_income_from_statements_enhanced(self):
        """Enhanced income extraction from bank statements"""
        declared_income = Decimal(str(self.application.gross_pay or 0))
        
        if declared_income <= 0:
            return None
        
        # Simulate more realistic income verification
        import random
        
        # Check if document is actually a bank statement
        doc_verification = self._verify_bank_statement_document()
        if not doc_verification['is_bank_statement']:
            return None
        
        # Simulate income extraction with better accuracy
        accuracy = doc_verification['confidence']
        
        if accuracy > 0.8:
            # High confidence - smaller variance
            variance = Decimal(str(random.uniform(-0.05, 0.05)))  # ±5%
        elif accuracy > 0.6:
            # Medium confidence - moderate variance
            variance = Decimal(str(random.uniform(-0.15, 0.10)))  # -15% to +10%
        else:
            # Low confidence - high variance or failure
            if random.random() < 0.3:
                return None  # Unable to extract
            variance = Decimal(str(random.uniform(-0.25, 0.15)))  # -25% to +15%
        
        verified_income = declared_income * (Decimal('1') + variance)
        return round(verified_income, 2)
    
    def _analyze_transaction_patterns(self):
        """Analyze transaction patterns for regularity"""
        result = {
            'regular_income': False,
            'income_frequency': 'unknown',
            'average_transaction': 0,
            'stability_score': 0
        }
        
        try:
            # Simulate transaction pattern analysis
            import random
            
            # Higher confidence if document is verified bank statement
            doc_verification = self._verify_bank_statement_document()
            if doc_verification['is_bank_statement'] and doc_verification['confidence'] > 0.7:
                # Simulate finding regular income patterns
                regular_patterns = random.choices([True, False], weights=[0.8, 0.2])[0]
                
                if regular_patterns:
                    result['regular_income'] = True
                    result['income_frequency'] = random.choice(['monthly', 'bi-weekly', 'weekly'])
                    result['stability_score'] = random.uniform(0.7, 0.95)
                else:
                    result['regular_income'] = False
                    result['stability_score'] = random.uniform(0.3, 0.6)
            else:
                result['regular_income'] = False
                result['stability_score'] = 0.2
                
        except Exception as e:
            print(f"Error analyzing transaction patterns: {str(e)}")
            result['stability_score'] = 0
        
        return result
    
    def _check_statement_red_flags(self):
        """Check for red flags in bank statements"""
        red_flags = []
        
        try:
            import random
            
            # Simulate red flag detection
            potential_flags = [
                'Multiple NSF (non-sufficient funds) transactions',
                'Gambling transactions detected',
                'Unusually large cash withdrawals',
                'Frequent loan repayments to other lenders',
                'Suspicious transaction patterns',
                'Account recently opened (less than 3 months)'
            ]
            
            # Randomly assign some red flags (30% chance per flag)
            for flag in potential_flags:
                if random.random() < 0.3:
                    red_flags.append(flag)
                    
        except Exception as e:
            print(f"Error checking statement red flags: {str(e)}")
        
        return red_flags
    
    def verify_payslips(self):
        """Verify payslip documents for authenticity and consistency"""
        result = {
            'status': 'pending',
            'issues': [],
            'confidence_score': 0,
            'payslip_analysis': {}
        }
        
        if not self.application.support_doc2:
            result['issues'].append('No payslips uploaded')
            result['status'] = 'failed'
            return result
        
        try:
            # Verify document type is actually a payslip
            doc_verification = self._verify_payslip_document()
            result['payslip_analysis']['document_verification'] = doc_verification
            result['confidence_score'] += doc_verification['confidence_score']
            
            if not doc_verification['is_payslip']:
                result['issues'].append('Uploaded document is not a valid payslip')
                result['confidence_score'] -= 50
            
            # Verify payslip content matches application
            payslip_data = self._extract_payslip_data()
            result['payslip_analysis']['extracted_data'] = payslip_data
            
            # Check income consistency
            declared_income = Decimal(str(self.application.gross_pay or 0))
            if payslip_data['gross_income'] > 0:
                income_variance = abs(declared_income - payslip_data['gross_income']) / declared_income * 100
                if income_variance > 10:
                    result['issues'].append(f'Payslip income differs by {income_variance:.1f}% from declared income')
                    result['confidence_score'] -= 30
                else:
                    result['confidence_score'] += 25
                
                result['payslip_analysis']['income_variance'] = income_variance
            
            # Check employee details match
            if not payslip_data['name_match']:
                result['issues'].append('Employee name on payslip does not match application')
                result['confidence_score'] -= 40
            
            # Check payslip authenticity indicators
            if not payslip_data['has_company_details']:
                result['issues'].append('Company details not visible on payslip')
                result['confidence_score'] -= 20
            
            if not payslip_data['has_tax_details']:
                result['issues'].append('Tax deduction details not visible')
                result['confidence_score'] -= 15
                
        except Exception as e:
            print(f"Error verifying payslips: {str(e)}")
            result['issues'].append('Error processing payslip documents')
            result['confidence_score'] -= 30
        
        # Determine overall status
        if result['confidence_score'] >= 75:
            result['status'] = 'verified'
        elif result['confidence_score'] >= 50:
            result['status'] = 'needs_review'
        else:
            result['status'] = 'failed'
        
        result['confidence_score'] = max(0, result['confidence_score'])
        return result
    
    def _verify_payslip_document(self):
        """Verify that uploaded document is actually a payslip"""
        result = {
            'is_payslip': False,
            'company_name': 'unknown',
            'pay_period': 'unknown',
            'confidence_score': 0
        }
        
        try:
            if self.application.support_doc2 and hasattr(self.application.support_doc2, 'path'):
                doc_path = self.application.support_doc2.path
                if os.path.exists(doc_path):
                    # Simulate payslip verification
                    import random
                    
                    # 70% chance it's actually a payslip
                    if random.random() < 0.7:
                        companies = ['Company A (Pty) Ltd', 'Company B CC', 'Company C (Pty) Ltd', 'Municipality']
                        result['is_payslip'] = True
                        result['company_name'] = random.choice(companies)
                        result['pay_period'] = random.choice(['Monthly', 'Bi-weekly', 'Weekly'])
                        result['confidence_score'] = random.uniform(0.7, 0.9)
                    else:
                        result['is_payslip'] = False
                        result['confidence_score'] = 0.3
                        
        except Exception as e:
            print(f"Error verifying payslip document: {str(e)}")
            result['confidence_score'] = 0
        
        return result
    
    def _extract_payslip_data(self):
        """Extract data from payslip document"""
        # Simulate payslip data extraction
        import random
        
        declared_income = Decimal(str(self.application.gross_pay or 0))
        app_name = f"{self.application.first_name} {self.application.last_name}".lower()
        
        # Simulate extraction accuracy
        if random.random() < 0.8:  # 80% chance of good extraction
            return {
                'gross_income': declared_income * Decimal(str(random.uniform(0.95, 1.05))),
                'net_income': declared_income * Decimal(str(random.uniform(0.75, 0.85))),
                'name_match': True,
                'has_company_details': True,
                'has_tax_details': True,
                'paye_number': f"PAYE{random.randint(100000, 999999)}",
                'confidence': 0.9
            }
        else:
            return {
                'gross_income': declared_income * Decimal(str(random.uniform(0.8, 1.2))),
                'net_income': declared_income * Decimal(str(random.uniform(0.7, 0.9))),
                'name_match': False,
                'has_company_details': random.choice([True, False]),
                'has_tax_details': random.choice([True, False]),
                'paye_number': 'NOT_FOUND',
                'confidence': 0.6
            }
    
    def _check_regular_income_pattern(self):
        """Check for regular income deposit patterns"""
        # This would analyze transaction dates and amounts
        # For demo, return True most of the time
        import random
        return random.random() > 0.2  # 80% chance of regular pattern
    
    def calculate_affordability(self):
        """Calculate affordability based on NCR requirements"""
        result = {
            'status': 'pending',
            'monthly_income': 0,
            'monthly_expenses': 0,
            'disposable_income': 0,
            'max_loan_amount': 0,
            'ncr_compliance': {},
            'issues': []
        }
        
        # Calculate monthly income
        gross_income = Decimal(str(self.application.gross_pay or 0))
        net_income = Decimal(str(self.application.net_pay or 0))
        
        if gross_income <= 0:
            result['issues'].append('Invalid or missing income information')
            result['status'] = 'failed'
            return result
        
        # Calculate monthly expenses from application
        expenses = (
            Decimal(str(self.application.expense_transport or 0)) +
            Decimal(str(self.application.expenses_loans or 0)) +
            Decimal(str(self.application.expenses_cellphone or 0)) +
            Decimal(str(self.application.expense_groceries or 0)) +
            Decimal(str(self.application.expense_other or 0))
        )
        
        # Calculate disposable income
        disposable_income = net_income - expenses
        
        # NCR affordability calculation
        # Maximum monthly installment should not exceed 30% of gross income
        max_monthly_installment = gross_income * Decimal('0.30')
        
        # Calculate maximum loan amount (simplified)
        # Using interest rate of 25% per annum (max for unsecured loans)
        interest_rate = Decimal('0.25')
        requested_term = Decimal(str(self.application.Loan_period or 1))
        
        # Calculate maximum loan based on installment capacity
        if interest_rate > 0 and requested_term > 0:
            monthly_rate = interest_rate / 12
            max_loan = (max_monthly_installment * (1 - (1 + monthly_rate) ** (-requested_term))) / monthly_rate
        else:
            max_loan = Decimal('0')
        
        # NCR compliance checks
        ncr_checks = {
            'income_verification': net_income > 0,
            'expense_calculation': expenses > 0,
            'disposable_income_positive': disposable_income > 0,
            'installment_within_limit': max_monthly_installment >= (self.application.required_loan or 0) * interest_rate / 12 / (1 - (1 + interest_rate/12) ** (-requested_term)),
            'affordability_ratio': (disposable_income / net_income * 100) if net_income > 0 else 0
        }
        
        # Determine affordability status
        requested_loan = Decimal(str(self.application.required_loan or 0))
        
        if requested_loan <= max_loan and disposable_income > 0:
            result['status'] = 'affordable'
        elif disposable_income > 0:
            result['status'] = 'marginal'
            result['issues'].append('Loan amount exceeds affordability limits')
        else:
            result['status'] = 'not_affordable'
            result['issues'].append('Insufficient disposable income')
        
        # Populate result
        result.update({
            'monthly_income': gross_income,
            'monthly_expenses': expenses,
            'disposable_income': disposable_income,
            'max_loan_amount': max_loan,
            'requested_loan_amount': requested_loan,
            'max_monthly_installment': max_monthly_installment,
            'ncr_compliance': ncr_checks,
            'affordability_ratio': ncr_checks['affordability_ratio']
        })
        
        return result
    
    def run_full_verification(self):
        """Run complete document verification and affordability check"""
        self.verification_results = {
            'id_verification': self.verify_id_document(),
            'bank_statement_verification': self.verify_bank_statements(),
            'payslip_verification': self.verify_payslips(),
            'affordability_check': self.calculate_affordability(),
            'overall_status': 'pending',
            'verification_date': datetime.now().isoformat()
        }
        
        # Determine overall status
        id_status = self.verification_results['id_verification']['status']
        bank_status = self.verification_results['bank_statement_verification']['status']
        payslip_status = self.verification_results['payslip_verification']['status']
        aff_status = self.verification_results['affordability_check']['status']
        
        # Enhanced verification logic with payslip verification
        critical_failures = 0
        needs_review_count = 0
        
        # Check for critical failures
        if id_status == 'failed':
            critical_failures += 1
        elif id_status == 'needs_review':
            needs_review_count += 1
            
        if bank_status == 'failed':
            critical_failures += 1
        elif bank_status == 'needs_review':
            needs_review_count += 1
            
        if payslip_status == 'failed':
            critical_failures += 1
        elif payslip_status == 'needs_review':
            needs_review_count += 1
            
        if aff_status == 'not_affordable':
            critical_failures += 1
        elif aff_status == 'marginal':
            needs_review_count += 1
        
        # Determine overall status
        if critical_failures >= 2:
            self.verification_results['overall_status'] = 'declined'
        elif critical_failures >= 1 or needs_review_count >= 3:
            self.verification_results['overall_status'] = 'needs_review'
        elif needs_review_count >= 1:
            self.verification_results['overall_status'] = 'needs_review'
        else:
            self.verification_results['overall_status'] = 'approved'
        
        # Add verification summary
        self.verification_results['verification_summary'] = {
            'critical_failures': critical_failures,
            'needs_review_count': needs_review_count,
            'total_checks': 4,
            'passed_checks': 4 - critical_failures - needs_review_count
        }
        
        return self.verification_results
