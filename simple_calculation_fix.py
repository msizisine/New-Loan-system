#!/usr/bin/env python
"""
Simple fix for monthly installment calculation
"""

from decimal import Decimal

def calculate_monthly_installment(principal, annual_rate_percent, months):
    """Calculate monthly installment using simple math"""
    monthly_rate = Decimal(str(annual_rate_percent)) / Decimal('100')
    
    if principal > 0 and months > 0:
        monthly_rate_decimal = monthly_rate / Decimal('100')
        denominator = (1 + monthly_rate_decimal) ** months
        monthly_installment = principal * monthly_rate_decimal / denominator
        monthly_installment = monthly_installment.quantize(Decimal('0.01'))
        return monthly_installment
    else:
        return Decimal('0')

# Test the calculation
if __name__ == "__main__":
    # Test with sample data
    principal = Decimal('35000')
    rate = 25  # 25% annual
    months = 18
    
    installment = calculate_monthly_installment(principal, rate, months)
    print(f"Principal: R{principal}")
    print(f"Rate: {rate}% annually")
    print(f"Months: {months}")
    print(f"Monthly Installment: R{installment}")
    
    # Expected: R2351.71
    expected = Decimal('2351.71')
    print(f"Expected: R{expected}")
    print(f"Difference: R{abs(installment - expected)}")
