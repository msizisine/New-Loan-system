# South African Micro-Lending Management System

A comprehensive Django-based loan management system designed for South African micro-lenders, compliant with National Credit Act regulations and FICA requirements.

## Features

- **Customer Management**: South African ID verification, FICA compliance, credit scoring
- **Loan Management**: Application, approval, disbursement, and repayment tracking
- **Payment Processing**: Automated payment scheduling with local payment methods
- **Analytics Dashboard**: Portfolio insights and financial metrics
- **User Roles**: Admin, loan officer, and customer access levels
- **Interest Calculations**: NCR-compliant interest rate calculations
- **Compliance Reporting**: NCR reporting and regulatory compliance

## South African Specific Features

- **ID Verification**: Smart ID card and South African ID number validation
- **FICA Compliance**: Document verification and address proof management
- **Credit Scoring**: Local credit bureau integration and affordability checks
- **Bank Verification**: South African bank account verification
- **NCR Compliance**: National Credit Regulator reporting requirements

## Tech Stack

- **Backend**: Django 4.2+, Django REST Framework
- **Frontend**: Django Templates with Bootstrap 5
- **Database**: PostgreSQL 14+
- **Authentication**: Django's built-in authentication system
- **Validation**: Django forms and DRF serializers
- **Reporting**: Django reports with PDF generation

## Getting Started

### Prerequisites
- Python 3.9+
- PostgreSQL 14+
- pip and virtualenv

### Installation

1. Clone the repository
2. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set up environment variables:
   ```bash
   cp .env.example .env
   ```
5. Run database migrations:
   ```bash
   python manage.py migrate
   ```
6. Create superuser:
   ```bash
   python manage.py createsuperuser
   ```
7. Start the development server:
   ```bash
   python manage.py runserver
   ```

## Project Structure

```
├── lending_system/     # Django project settings
├── apps/              # Django applications
│   ├── customers/     # Customer management
│   ├── loans/         # Loan management
│   ├── payments/      # Payment processing
│   ├── compliance/    # NCR compliance
│   └── dashboard/     # Analytics dashboard
├── templates/         # Django templates
├── static/           # Static files
├── media/            # User uploaded files
└── requirements.txt  # Python dependencies
```

## API Documentation

API endpoints are available through Django REST Framework at `/api/` when running the development server.

## License

MIT License
