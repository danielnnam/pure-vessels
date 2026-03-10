import requests
import uuid
from django.conf import settings
from django.shortcuts import render, redirect
from .forms import DonationForm
from .models import Donation


def donate(request):

    if request.method == "POST":
        form = DonationForm(request.POST)

        if form.is_valid():
            donation = form.save(commit=False)

            reference = str(uuid.uuid4())
            donation.reference = reference
            donation.save()

            # Check payment method
            if donation.payment_method == 'paystack':
                amount = int(donation.amount) * 100  # Paystack uses kobo

                headers = {
                    "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
                    "Content-Type": "application/json"
                }

                data = {
                    "email": donation.email,
                    "amount": amount,
                    "reference": reference,
                    "callback_url": request.build_absolute_uri('/donation/verify/')
                }

                try:
                    response = requests.post(
                        "https://api.paystack.co/transaction/initialize",
                        json=data,
                        headers=headers
                    )

                    res = response.json()

                    if res["status"]:
                        return redirect(res["data"]["authorization_url"])
                    else:
                        # Handle Paystack error
                        return render(request, "public/failed.html", {"error": res.get("message", "Payment initialization failed")})
                except Exception as e:
                    return render(request, "public/failed.html", {"error": str(e)})
            
            elif donation.payment_method == 'bank':
                # For bank transfer, show success page with instructions
                return render(request, "public/success.html", {"bank_transfer": True, "donation": donation})

    else:
        form = DonationForm()

    return render(request, "public/donate.html", {"form": form})

def verify_payment(request):

    reference = request.GET.get('reference')

    headers = {
        "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"
    }

    url = f"https://api.paystack.co/transaction/verify/{reference}"

    response = requests.get(url, headers=headers)
    res = response.json()

    if res["status"] and res["data"]["status"] == "success":

        donation = Donation.objects.get(reference=reference)
        donation.paid = True
        donation.save()

        return render(request, "public/success.html")

    return render(request, "public/failed.html")