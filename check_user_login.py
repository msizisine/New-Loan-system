import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lending_system.settings')
django.setup()

from django.contrib.auth.models import User
from apps.customers.models import Customer
from apps.loans.models import Loan

id_number = '8910210542082'

print(f"Checking user with ID: {id_number}")
print("=" * 50)

# Check User model
print("\n1. Checking User model:")
try:
    user = User.objects.get(username=id_number)
    print(f"   Found User: {user.username}")
    print(f"   Email: {user.email}")
    print(f"   Is active: {user.is_active}")
    print(f"   Is staff: {user.is_staff}")
    print(f"   Is superuser: {user.is_superuser}")
except User.DoesNotExist:
    print(f"   User not found with username: {id_number}")

try:
    user = User.objects.get(email=id_number)
    print(f"   Found User with email: {user.username}")
    print(f"   Email: {user.email}")
    print(f"   Is active: {user.is_active}")
except User.DoesNotExist:
    print(f"   User not found with email: {id_number}")

# Check Customer model
print("\n2. Checking Customer model:")
try:
    customer = Customer.objects.get(south_african_id=id_number)
    print(f"   Found Customer: {customer.full_name}")
    print(f"   Email: {customer.email_address}")
    print(f"   User ID: {customer.user.id if customer.user else 'No user linked'}")
    print(f"   User Username: {customer.user.username if customer.user else 'No user linked'}")
    print(f"   User Email: {customer.user.email if customer.user else 'No user linked'}")
    print(f"   User is active: {customer.user.is_active if customer.user else 'N/A'}")
except Customer.DoesNotExist:
    print(f"   Customer not found with south_african_id: {id_number}")

# Check Loan model
print("\n3. Checking Loan model:")
loans = Loan.objects.filter(south_african_id=id_number)
if loans.exists():
    print(f"   Found {loans.count()} loan(s) with south_african_id:")
    for loan in loans:
        print(f"   - Loan ID: {loan.id}, Status: {loan.status}, Customer: {loan.customer.full_name if loan.customer else 'None'}")
else:
    print(f"   No loans found with south_african_id: {id_number}")

# Check User ID 5 specifically
print("\n4. Checking User ID 5 (linked to customer):")
try:
    user = User.objects.get(id=5)
    print(f"   User ID: {user.id}")
    print(f"   Username: {user.username}")
    print(f"   Email: {user.email}")
    print(f"   Is active: {user.is_active}")
    print(f"   Is staff: {user.is_staff}")
    print(f"   Is superuser: {user.is_superuser}")
except User.DoesNotExist:
    print(f"   User ID 5 not found")

# Check all users
print("\n5. All users in database:")
for user in User.objects.all():
    print(f"   ID: {user.id}, Username: {user.username}, Email: {user.email}, Active: {user.is_active}")

# Check all customers
print("\n6. All customers in database:")
for customer in Customer.objects.all():
    print(f"   Name: {customer.full_name}, ID: {customer.south_african_id}, User ID: {customer.user.id if customer.user else 'None'}, User Username: {customer.user.username if customer.user else 'None'}")
