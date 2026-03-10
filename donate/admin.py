from django.contrib import admin
from .models import Donation

@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):

    list_display = (
        "full_name",
        "email",
        "amount",
        "program",
        "paid",
        "created_at"
    )

    list_filter = ("paid", "program")
    search_fields = ("full_name", "email")