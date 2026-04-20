def calculate_monthly_installment(loan_amount, annual_rate, loan_period_months):
    """
    Calculate monthly installment for a loan using simple interest.
    
    Args:
        loan_amount (float): The principal loan amount
        annual_rate (float): Annual interest rate as percentage (e.g., 25 for 25%)
        loan_period_months (int): Loan term in months
    
    Returns:
        float: Monthly installment amount
    """
    try:
        # Convert to float and handle edge cases
        principal = float(loan_amount) if loan_amount else 0
        rate = float(annual_rate) / 100 if annual_rate else 0
        months = int(loan_period_months) if loan_period_months else 1
        
        if principal <= 0 or months <= 0:
            return 0
        
        # Calculate simple interest for the entire period
        total_interest = principal * rate * (months / 12)
        
        # Total amount to be repaid
        total_repayment = principal + total_interest
        
        # Monthly installment
        monthly_installment = total_repayment / months
        
        return round(monthly_installment, 2)
        
    except (ValueError, TypeError, ZeroDivisionError):
        return 0


def calculate_total_repayment(loan_amount, annual_rate, loan_period_months):
    """
    Calculate total repayment amount for a loan.
    
    Args:
        loan_amount (float): The principal loan amount
        annual_rate (float): Annual interest rate as percentage
        loan_period_months (int): Loan term in months
    
    Returns:
        float: Total repayment amount
    """
    try:
        principal = float(loan_amount) if loan_amount else 0
        rate = float(annual_rate) / 100 if annual_rate else 0
        months = int(loan_period_months) if loan_period_months else 0
        
        if principal <= 0 or months <= 0:
            return principal
        
        # Calculate simple interest
        total_interest = principal * rate * (months / 12)
        
        # Total amount to be repaid
        total_repayment = principal + total_interest
        
        return round(total_repayment, 2)
        
    except (ValueError, TypeError):
        return 0


def calculate_initiation_fee(loan_amount):
    """
    Calculate initiation fee (1% of loan amount as per NCR guidelines).
    
    Args:
        loan_amount (float): The principal loan amount
    
    Returns:
        float: Initiation fee amount
    """
    try:
        principal = float(loan_amount) if loan_amount else 0
        return round(principal * 0.01, 2)
    except (ValueError, TypeError):
        return 0


def calculate_service_fee(loan_amount):
    """
    Calculate service fee (0.5% of loan amount as per NCR guidelines).
    
    Args:
        loan_amount (float): The principal loan amount
    
    Returns:
        float: Service fee amount
    """
    try:
        principal = float(loan_amount) if loan_amount else 0
        return round(principal * 0.005, 2)
    except (ValueError, TypeError):
        return 0
