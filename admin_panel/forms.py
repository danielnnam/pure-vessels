# forms.py
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from .models import *


class UserForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        required=False  # important when editing
    )

    email = forms.CharField(
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Enter email address"
        })
    )

    username = forms.CharField(
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter username"
        })
    )

    phone_number = forms.CharField(
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter phone number"
        })
    )

    class Meta:
        model = CustomUsers
        fields = [
            "email",
            "username",
            "phone_number",
            "is_active",
            "is_staff",
            "is_superuser",
        ]
        widgets = {
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_staff": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_superuser": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        self.request_user = kwargs.pop("request_user")
        super().__init__(*args, **kwargs)

        # 🚫 STAFF RESTRICTIONS
        if not self.request_user.is_superuser:
            self.fields.pop("is_superuser", None)  # cannot grant superuser
            self.fields.pop("is_staff", None)      # cannot grant staff

    def save(self, commit=True):
        user = super().save(commit=False)

        # =============================
        # PASSWORD (only if provided)
        # =============================
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)

        # =============================
        # PROTECT PRIVILEGES ON EDIT
        # =============================
         # Only allow superuser to set is_staff or is_superuser
        if not self.request_user.is_superuser:
            # Protect privileges
            if user.pk:  # editing existing user
                old = CustomUsers.objects.get(pk=user.pk)
                # If staff editing other user, prevent changing superuser
                if old.is_superuser:
                    raise forms.ValidationError("You cannot edit a superuser.")
                user.is_staff = old.is_staff
                user.is_superuser = old.is_superuser
            else:
                # creating new user by staff: ensure no staff or superuser is assigned
                user.is_staff = False
                user.is_superuser = False


        if commit:
            user.save()
        return user


class ContentForm(forms.ModelForm):
    class Meta:
        model = Content
        fields = [
            'title', 'content_type', 'category', 'author',
            'status', 'short_description', 'body', 
            'featured_image', 'featured_video', 'is_active', 'publish_date'
        ]