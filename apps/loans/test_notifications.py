"""
Test notification settings for development and testing
"""

# Development mode flag - set to True for testing, False for production
DEVELOPMENT_MODE = False

# Test recipients for different notification services
TEST_RECIPIENTS = {
    'email': ['test.user@example.com', 'admin@lesedicash.co.za'],
    'sms': ['+27831111111', '+27832222222'],
    'whatsapp': ['+27831111111', '+27832222222']
}

# Test notification settings
TEST_SMS_SETTINGS = {
    'api_key': 'TEST_SMS_API_KEY',
    'from_number': '+27831111111',
    'provider': 'test_provider'
}

TEST_WHATSAPP_SETTINGS = {
    'account_sid': 'TEST_TWILIO_ACCOUNT_SID',
    'auth_token': 'TEST_TWILIO_AUTH_TOKEN',
    'from_number': '+27831111111'
}

TEST_EMAIL_SETTINGS = {
    'backend': 'django.core.mail.backends.console.EmailBackend',
    'host': 'smtp.test.com',
    'port': 587,
    'username': 'test@test.com',
    'password': 'test_password',
    'use_tls': True
}
