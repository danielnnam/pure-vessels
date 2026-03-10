from django.urls import path
from . import views

urlpatterns = [
    path("donate/", views.donate, name="donate"),
    path("donation/verify/", views.verify_payment, name="verify_payment"),
]