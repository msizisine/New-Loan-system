from apps.loans.models import Loan

updated = 0
for loan in Loan.objects.all():
    if loan.customer and loan.customer.south_african_id and not loan.south_african_id:
        loan.south_african_id = loan.customer.south_african_id
        loan.save()
        updated = updated + 1

print("Updated " + str(updated) + " loans with south_african_id")
