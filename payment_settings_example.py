"""
Payment Provider Configuration Settings
Add these to your Django settings.py file
"""

# Ozow Payment Configuration
OZOW_SITE_ID = 'your_ozow_site_id'
OZOW_PRIVATE_KEY = 'your_ozow_private_key'
OZOW_API_KEY = 'your_ozow_api_key'
OZOW_TEST_MODE = True  # Set to False for production

# Stripe Configuration
STRIPE_SECRET_KEY = 'sk_test_your_stripe_secret_key'  # Use sk_live_ for production
STRIPE_PUBLISHABLE_KEY = 'pk_test_your_stripe_publishable_key'  # Use pk_live_ for production
STRIPE_TEST_MODE = True  # Set to False for production

# PayGate Configuration
PAYGATE_MERCHANT_ID = 'your_paygate_merchant_id'
PAYGATE_SECRET_KEY = 'your_paygate_secret_key'
PAYGATE_TEST_MODE = True  # Set to False for production

# PayFast Configuration
PAYFAST_MERCHANT_ID = 'your_payfast_merchant_id'
PAYFAST_MERCHANT_KEY = 'your_payfast_merchant_key'
PAYFAST_PASSPHRASE = 'your_payfast_passphrase'  # Optional but recommended
PAYFAST_TEST_MODE = True  # Set to False for production

# Base URL for webhooks and redirects
BASE_URL = 'https://your-domain.com'  # Update with your domain
