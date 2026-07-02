from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class UserRegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["email", "full_name", "phone_number", "department", "semester"]
        widgets = {
            "department": forms.Select(attrs={"class": "custom-input custom-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["department"].empty_label = "— Select your department —"


class OTPVerificationForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "custom-input", "placeholder": "your.email@college.edu"}),
        label="Email Address",
    )
    code = forms.CharField(
        max_length=6,
        widget=forms.TextInput(attrs={"class": "custom-input", "placeholder": "Enter the 6-digit OTP"}),
        label="Verification Code",
    )
