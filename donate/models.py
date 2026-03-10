from django.db import models

class Donation(models.Model):
    PROGRAM_CHOICES = [
        ('feeding', 'Feeding Program'),
        ('education', 'Education Support'),
        ('medical', 'Medical Outreach'),
        ('orphanage', 'Orphanage Care'),
        ('emergency', 'Emergency Relief'),
    ]

    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)

    amount = models.DecimalField(max_digits=10, decimal_places=2)

    program = models.CharField(
        max_length=50,
        choices=PROGRAM_CHOICES,
        blank=True,
        null=True
    )

    payment_method = models.CharField(max_length=50)

    reference = models.CharField(max_length=200, blank=True, null=True)

    paid = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} - ₦{self.amount}"