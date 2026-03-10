from django import forms
from .models import Donation

class DonationForm(forms.ModelForm):

    class Meta:
        model = Donation
        fields = [
            'full_name',
            'email',
            'phone',
            'address',
            'amount',
            'program',
            'payment_method'
        ]