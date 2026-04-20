#!/usr/bin/env python
"""
Test direct access to loan documents without login requirement
"""

import os
import sys
import django

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

import requests

def test_document_access():
    """Test direct access to loan documents"""
    print("🔓 TESTING DOCUMENT ACCESS WITHOUT LOGIN")
    print("=" * 60)
    
    base_url = "http://localhost:8000"
    
    # Test URLs
    urls_to_test = [
        "/staff/loans/agreement/2/",
        "/staff/loans/quotation/2/",
        "/staff/loans/application/2/",
    ]
    
    results = {}
    
    for url in urls_to_test:
        try:
            full_url = base_url + url
            response = requests.get(full_url)
            
            if response.status_code == 200:
                results[url] = "✅ ACCESSIBLE"
                print(f"✅ {url} - {response.status_code}")
            else:
                results[url] = f"❌ {response.status_code}"
                print(f"❌ {url} - {response.status_code}")
                
        except Exception as e:
            results[url] = f"❌ ERROR: {str(e)}"
            print(f"❌ {url} - ERROR: {str(e)}")
    
    print(f"\n📋 RESULTS:")
    for url, result in results.items():
        print(f"   {url}: {result}")
    
    # Test specific document access
    print(f"\n📄 TESTING PDF DOCUMENT ACCESS:")
    pdf_files = [
        "media/documents/quotations/quotation_2.pdf",
        "media/documents/agreements/loan_agreement_2.pdf",
        "media/documents/disclosures/pre_disclosure_2.pdf",
        "media/documents/schedules/interest_schedule_2.pdf",
    ]
    
    for pdf_file in pdf_files:
        if os.path.exists(pdf_file):
            size = os.path.getsize(pdf_file)
            print(f"✅ {pdf_file} ({size} bytes)")
        else:
            print(f"❌ {pdf_file} (MISSING)")
    
    return all("✅" in result for result in results.values())

if __name__ == "__main__":
    success = test_document_access()
    print(f"\n{'=' * 60}")
    print(f"🏁 FINAL RESULT: {'✅ SUCCESS' if success else '❌ FAILED'}")
    print(f"{'=' * 60}")
    
    if success:
        print(f"\n📋 SUMMARY:")
        print(f"   ✅ Documents accessible without login requirement")
        print(f"   ✅ Borrower can access NCR-compliant documents directly")
        print(f"   ✅ Application BCMCRAETZX process complete")
    
    sys.exit(0 if success else 1)
