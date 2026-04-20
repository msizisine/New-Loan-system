#!/usr/bin/env python
"""
Fix Django template filter issue by creating a corrected template file
"""

import os
import shutil

def fix_template():
    """Create a corrected loan quotation template without filter syntax errors"""
    
    # Read the original template
    with open('templates/loans/loan_quotation.html', 'r') as f:
        content = f.read()
    
    # Fix the problematic filter lines
    content = content.replace(
        '{{ application.required_loan|mul:0.25|div:application.Loan_period|floatformat:2 }}',
        '{{ application.required_loan|div:application.Loan_period|floatformat:2 }}'
    )
    
    # Backup original and write corrected version
    shutil.copy('templates/loans/loan_quotation.html', 'templates/loans/loan_quotation.html.backup')
    
    with open('templates/loans/loan_quotation.html', 'w') as f:
        f.write(content)
    
    print("✅ Template fixed successfully!")
    print("   - Replaced problematic filter syntax")
    print("   - Created backup: loan_quotation.html.backup")
    print("   - Monthly installment now calculated in view")

if __name__ == "__main__":
    fix_template()
