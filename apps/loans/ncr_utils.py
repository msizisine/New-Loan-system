"""
NCR (National Credit Regulator) compliance utilities for loan calculations
"""

from decimal import Decimal
from datetime import datetime


class NCRCompliance:
    """NCR compliance helper class for loan calculations and validations"""
    
    # NCR prescribed maximum interest rates (official NCR guidelines)
    # Annual percentage rates as per NCR regulations
    MAX_INTEREST_RATES_ANNUAL = {
        'mortgage': {
            'max_rate': Decimal('19.5'),  # 19.5% per annum
            'description': 'Mortgage agreements'
        },
        'credit_facilities': {
            'max_rate': Decimal('21.5'),  # 21.5% per annum
            'description': 'Credit facilities'
        },
        'unsecured_credit': {
            'max_rate': Decimal('28.5'),  # 28.5% per annum
            'description': 'Unsecured credit transactions'
        },
        'short_term_first': {
            'max_rate': Decimal('60.00'),  # 5% per month = 60% per annum (first loan)
            'description': 'Short-term transactions (first loan)'
        },
        'short_term_subsequent': {
            'max_rate': Decimal('36.00'),  # 3% per month = 36% per annum (subsequent)
            'description': 'Short-term transactions (subsequent loans)'
        },
        'developmental_credit': {
            'max_rate': Decimal('34.5'),  # 34.5% per annum
            'description': 'Developmental credit agreements'
        },
        'other_credit': {
            'max_rate': Decimal('24.5'),  # 24.5% per annum
            'description': 'Other credit agreements'
        }
    }
    
    # Monthly equivalent rates for calculation purposes
    MAX_INTEREST_RATES_MONTHLY = {
        'mortgage': Decimal('1.625'),  # 19.5% / 12
        'credit_facilities': Decimal('1.792'),  # 21.5% / 12
        'unsecured_credit': Decimal('2.375'),  # 28.5% / 12
        'short_term_first': Decimal('5.0'),    # 5% per month
        'short_term_subsequent': Decimal('3.0'),    # 3% per month
        'developmental_credit': Decimal('2.875'),  # 34.5% / 12
        'other_credit': Decimal('2.042'),  # 24.5% / 12
    }
    
    # NCR prescribed maximum initiation fees
    MAX_INITIATION_FEES = {
        'mortgage': {
            'base': Decimal('1000.00'),  # R1,000 base fee
            'percentage': Decimal('0.10'),  # 10% of amount exceeding R10,000
            'threshold': Decimal('10000.00'),  # Amount exceeding this gets percentage
            'maximum': Decimal('5000.00')  # R5,000 maximum
        },
        'unsecured_loans': {
            'base': Decimal('150.00'),    # R150 base fee
            'percentage': Decimal('0.10'),  # 10% of amount exceeding R1,000
            'threshold': Decimal('1000.00'),   # Amount exceeding this gets percentage
            'maximum': Decimal('1000.00')  # R1,000 maximum
        },
        'credit_facilities': {
            'base': Decimal('150.00'),    # R150 base fee
            'percentage': Decimal('0.10'),  # 10% of amount exceeding R1,000
            'threshold': Decimal('1000.00'),   # Amount exceeding this gets percentage
            'maximum': Decimal('1000.00')  # R1,000 maximum
        }
    }
    
    # NCR prescribed maximum service fees
    MAX_SERVICE_FEE = {
        'monthly': Decimal('60.00')  # R60 per month maximum
    }
    
    # NCR affordability guidelines
    MAX_DEBT_TO_INCOME_RATIO = Decimal('0.30')  # 30% of net income
    MAX_EXPENSES_TO_INCOME_RATIO = Decimal('0.60')  # 60% of gross income
    
    @classmethod
    def get_max_interest_rate(cls, loan_term_months, loan_type='unsecured_credit', is_first_loan=True):
        """
        Get the maximum allowed interest rate based on loan type and term
        
        Args:
            loan_term_months (int): Loan term in months
            loan_type (str): Type of loan (unsecured_credit, credit_facilities, etc.)
            is_first_loan (bool): Whether this is the first short-term loan
            
        Returns:
            Decimal: Maximum monthly interest rate as percentage
        """
        if loan_type == 'short_term':
            # Short-term loans have different rates for first vs subsequent loans
            if is_first_loan:
                return cls.MAX_INTEREST_RATES_MONTHLY['short_term_first']
            else:
                return cls.MAX_INTEREST_RATES_MONTHLY['short_term_subsequent']
        elif loan_type == 'mortgage':
            return cls.MAX_INTEREST_RATES_MONTHLY['mortgage']
        elif loan_type == 'credit_facilities':
            return cls.MAX_INTEREST_RATES_MONTHLY['credit_facilities']
        elif loan_type == 'developmental_credit':
            return cls.MAX_INTEREST_RATES_MONTHLY['developmental_credit']
        elif loan_type == 'other_credit':
            return cls.MAX_INTEREST_RATES_MONTHLY['other_credit']
        else:
            # Default to unsecured credit
            return cls.MAX_INTEREST_RATES_MONTHLY['unsecured_credit']
    
    @classmethod
    def get_max_annual_rate(cls, loan_type='unsecured_credit', is_first_loan=True):
        """
        Get maximum allowed annual interest rate based on loan type
        
        Args:
            loan_type (str): Type of loan
            is_first_loan (bool): Whether this is a first short-term loan
        
        Returns:
            Decimal: Maximum annual interest rate as percentage
        """
        if loan_type == 'mortgage':
            return cls.MAX_INTEREST_RATES_ANNUAL['mortgage']['max_rate']
        elif loan_type == 'short_term':
            # Short-term loans have different rates for first vs subsequent loans
            if is_first_loan:
                return cls.MAX_INTEREST_RATES_ANNUAL['short_term_first']['max_rate']
            else:
                return cls.MAX_INTEREST_RATES_ANNUAL['short_term_subsequent']['max_rate']
        elif loan_type == 'credit_facilities':
            return cls.MAX_INTEREST_RATES_ANNUAL['credit_facilities']['max_rate']
        elif loan_type == 'developmental_credit':
            return cls.MAX_INTEREST_RATES_ANNUAL['developmental_credit']['max_rate']
        elif loan_type == 'other_credit':
            return cls.MAX_INTEREST_RATES_ANNUAL['other_credit']['max_rate']
        else:
            # Default to unsecured credit
            return cls.MAX_INTEREST_RATES_ANNUAL['unsecured_credit']['max_rate']
    
    @classmethod
    def calculate_initiation_fee(cls, loan_amount, loan_type='unsecured_loans'):
        """
        Calculate NCR compliant initiation fee based on loan type
        
        Args:
            loan_amount (Decimal): Loan amount
            loan_type (str): Type of loan (mortgage, unsecured_loans, credit_facilities)
            
        Returns:
            Decimal: Initiation fee
        """
        if loan_type not in cls.MAX_INITIATION_FEES:
            # Default to unsecured loans if loan type not recognized
            loan_type = 'unsecured_loans'
        
        fee_config = cls.MAX_INITIATION_FEES[loan_type]
        base_fee = fee_config['base']
        threshold = fee_config['threshold']
        percentage = fee_config['percentage']
        max_fee = fee_config['maximum']
        
        # Calculate fee based on NCR formula
        if loan_amount > threshold:
            percentage_fee = (loan_amount - threshold) * percentage
            total_fee = base_fee + percentage_fee
        else:
            total_fee = base_fee
        
        return min(total_fee, max_fee)
    
    @classmethod
    def calculate_monthly_service_fee(cls, loan_amount):
        """
        Calculate NCR compliant monthly service fee
        
        Args:
            loan_amount (Decimal): Loan amount
            
        Returns:
            Decimal: Monthly service fee (capped at R60)
        """
        # NCR mandates maximum of R60 per month for service fees
        # The old percentage-based calculation has been replaced by fixed maximum
        return cls.MAX_SERVICE_FEE['monthly']
    
    @classmethod
    def validate_interest_rate(cls, proposed_rate, loan_term_months, loan_type='unsecured_credit', is_first_loan=True):
        """
        Validate if proposed interest rate complies with NCR guidelines
        
        Args:
            proposed_rate (Decimal/float/int): Proposed interest rate (monthly percentage)
            loan_term_months (int): Loan term in months
            loan_type (str): Type of loan
            is_first_loan (bool): Whether this is a first short-term loan
            
        Returns:
            dict: Validation result with details
        """
        # Convert input to Decimal for consistency
        proposed_rate = Decimal(str(proposed_rate))
        
        max_rate = cls.get_max_interest_rate(loan_term_months, loan_type, is_first_loan)
        max_annual_rate = cls.get_max_annual_rate(loan_type, is_first_loan)
        
        is_valid = proposed_rate <= max_rate
        
        return {
            'is_valid': is_valid,
            'proposed_rate': proposed_rate,
            'max_allowed_rate': max_rate,
            'max_allowed_annual_rate': max_annual_rate,
            'excess_amount': max(Decimal('0'), proposed_rate - max_rate),
            'loan_type': loan_type,
            'loan_term_category': cls._get_term_category(loan_term_months),
            'recommendation': cls._get_rate_recommendation(proposed_rate, max_rate, loan_type)
        }
    
    @classmethod
    def calculate_monthly_installment(cls, principal, interest_rate_monthly, term_months):
        """
        Calculate monthly installment using standard loan formula
        
        Args:
            principal (Decimal/float/int): Loan amount
            interest_rate_monthly (Decimal/float/int): Monthly interest rate as percentage
            term_months (int): Loan term in months
            
        Returns:
            Decimal: Monthly installment amount
        """
        # Convert inputs to Decimal for consistency
        principal = Decimal(str(principal))
        interest_rate_monthly = Decimal(str(interest_rate_monthly))
        
        if principal <= 0 or term_months <= 0:
            return Decimal('0')
        
        # Convert percentage to decimal
        monthly_rate = interest_rate_monthly / 100
        
        # Standard loan amortization formula
        if monthly_rate == 0:
            return (principal / term_months).quantize(Decimal('0.01'))
        
        installment = principal * monthly_rate / (1 - (1 + monthly_rate) ** (-term_months))
        
        return installment.quantize(Decimal('0.01'))
    
    @classmethod
    def check_affordability(cls, net_income, monthly_expenses, proposed_monthly_payment):
        """
        Check if loan is affordable according to NCR guidelines
        
        Args:
            net_income (Decimal/float/int): Monthly net income
            monthly_expenses (Decimal/float/int): Monthly expenses
            proposed_monthly_payment (Decimal/float/int): Proposed monthly loan payment
            
        Returns:
            dict: Affordability assessment
        """
        # Convert inputs to Decimal for consistency
        net_income = Decimal(str(net_income))
        monthly_expenses = Decimal(str(monthly_expenses))
        proposed_monthly_payment = Decimal(str(proposed_monthly_payment))
        
        disposable_income = net_income - monthly_expenses
        debt_to_income_ratio = proposed_monthly_payment / net_income if net_income > 0 else Decimal('1')
        expenses_to_income_ratio = monthly_expenses / net_income if net_income > 0 else Decimal('1')
        
        is_affordable = (
            disposable_income > 0 and
            debt_to_income_ratio <= cls.MAX_DEBT_TO_INCOME_RATIO and
            expenses_to_income_ratio <= cls.MAX_EXPENSES_TO_INCOME_RATIO
        )
        
        return {
            'is_affordable': is_affordable,
            'disposable_income': disposable_income,
            'debt_to_income_ratio': debt_to_income_ratio,
            'expenses_to_income_ratio': expenses_to_income_ratio,
            'max_allowed_payment': net_income * cls.MAX_DEBT_TO_INCOME_RATIO,
            'issues': cls._get_affordability_issues(
                disposable_income, debt_to_income_ratio, expenses_to_income_ratio
            )
        }
    
    @classmethod
    def generate_loan_summary(cls, loan_amount, interest_rate, term_months, net_income=None, monthly_expenses=None, loan_type='unsecured_credit'):
        """
        Generate comprehensive loan summary with NCR compliance check
        
        Args:
            loan_amount (Decimal/float/int): Loan amount
            interest_rate (Decimal/float/int): Interest rate (monthly percentage)
            term_months (int): Loan term in months
            net_income (Decimal/float/int, optional): Monthly net income
            monthly_expenses (Decimal/float/int, optional): Monthly expenses
            loan_type (str): Type of loan for NCR compliance
            
        Returns:
            dict: Comprehensive loan summary
        """
        # Convert inputs to Decimal for consistency
        loan_amount = Decimal(str(loan_amount))
        interest_rate = Decimal(str(interest_rate))
        if net_income is not None:
            net_income = Decimal(str(net_income))
        if monthly_expenses is not None:
            monthly_expenses = Decimal(str(monthly_expenses))
        
        # Calculate loan details using updated NCR methods
        monthly_installment = cls.calculate_monthly_installment(loan_amount, interest_rate, term_months)
        initiation_fee = cls.calculate_initiation_fee(loan_amount, loan_type)
        monthly_service_fee = cls.calculate_monthly_service_fee(loan_amount)
        
        # Total cost of credit
        total_interest = (monthly_installment * term_months) - loan_amount
        total_fees = initiation_fee + (monthly_service_fee * term_months)
        total_cost_of_credit = total_interest + total_fees
        total_repayment = loan_amount + total_cost_of_credit
        
        # Validate interest rate with new NCR guidelines
        rate_validation = cls.validate_interest_rate(interest_rate, term_months, loan_type)
        
        # Check affordability if income data provided
        affordability = None
        if net_income and monthly_expenses:
            affordability = cls.check_affordability(net_income, monthly_expenses, monthly_installment)
        
        return {
            'loan_amount': loan_amount,
            'interest_rate': interest_rate,
            'term_months': term_months,
            'loan_type': loan_type,
            'monthly_installment': monthly_installment,
            'initiation_fee': initiation_fee,
            'monthly_service_fee': monthly_service_fee,
            'total_interest': total_interest,
            'total_fees': total_fees,
            'total_cost_of_credit': total_cost_of_credit,
            'total_repayment': total_repayment,
            'rate_validation': rate_validation,
            'affordability': affordability,
            'ncr_compliant': rate_validation['is_valid'] and (affordability['is_affordable'] if affordability else True),
            'annual_interest_rate': interest_rate * 12,
            'max_annual_rate': rate_validation.get('max_allowed_annual_rate', cls.get_max_annual_rate(loan_type))
        }
    
    @classmethod
    def _get_term_category(cls, loan_term_months):
        """Get the term category description"""
        if loan_term_months <= 6:
            return 'Short-term loans (up to 6 months)'
        elif loan_term_months <= 24:
            return 'Medium-term loans (6-24 months)'
        else:
            return 'Long-term loans (over 24 months)'
    
    @classmethod
    def _get_rate_recommendation(cls, proposed_rate, max_rate, loan_type):
        """Get rate recommendation based on validation"""
        if proposed_rate <= max_rate:
            annual_rate = proposed_rate * 12
            max_annual = cls.get_max_annual_rate(loan_type)
            return f"Rate is within NCR guidelines. Annual rate: {annual_rate:.2f}% (Max: {max_annual:.2f}%)"
        else:
            annual_rate = proposed_rate * 12
            max_annual = cls.get_max_annual_rate(loan_type)
            excess = proposed_rate - max_rate
            return f"Rate exceeds NCR maximum by {excess:.2f}% per month. Annual rate: {annual_rate:.2f}% (Max: {max_annual:.2f}%)"
    
    @classmethod
    def _get_affordability_issues(cls, disposable_income, debt_ratio, expenses_ratio):
        """Get list of affordability issues"""
        issues = []
        
        if disposable_income <= 0:
            issues.append("No disposable income available")
        
        if debt_ratio > cls.MAX_DEBT_TO_INCOME_RATIO:
            issues.append(f"Debt-to-income ratio ({debt_ratio:.1%}) exceeds NCR maximum ({cls.MAX_DEBT_TO_INCOME_RATIO:.1%})")
        
        if expenses_ratio > cls.MAX_EXPENSES_TO_INCOME_RATIO:
            issues.append(f"Expenses-to-income ratio ({expenses_ratio:.1%}) exceeds NCR maximum ({cls.MAX_EXPENSES_TO_INCOME_RATIO:.1%})")
        
        return issues
