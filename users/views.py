from django.contrib.auth import authenticate, login, logout
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.contrib import messages
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings

from .forms import OTPVerificationForm, UserRegistrationForm
from .models import RegistrationOTP, User


def _send_registration_otp(request, user):
    otp = RegistrationOTP.create_for_user(user)
    subject = f"Your {settings.DEFAULT_FROM_EMAIL} verification code"
    context = {
        "user": user,
        "otp": otp.code,
        "expires_at": otp.expires_at,
    }
    text_body = render_to_string("emails/registration_otp.txt", context)
    html_body = render_to_string("emails/registration_otp.html", context)
    from_email = settings.DEFAULT_FROM_EMAIL
    msg = EmailMultiAlternatives(subject, text_body, from_email, [user.email])
    msg.attach_alternative(html_body, "text/html")
    msg.send(fail_silently=True)


def register(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()
            _send_registration_otp(request, user)
            request.session["otp_user_id"] = user.id
            messages.info(
                request,
                "Registration started. A verification code has been sent to your email. Enter it below to complete registration.",
            )
            return redirect("verify_registration_otp")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field.capitalize()}: {error}")
    else:
        form = UserRegistrationForm()

    return render(request, "users/register.html", {"form": form})


def verify_registration_otp(request):
    if request.method == "POST":
        form = OTPVerificationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            code = form.cleaned_data["code"]
            user = get_object_or_404(User, email=email)
            otp = (
                RegistrationOTP.objects.filter(user=user, code=code, purpose="REGISTER", used=False)
                .order_by("-created_at")
                .first()
            )
            if otp and otp.is_valid:
                user.is_active = True
                user.save()
                otp.used = True
                otp.save()
                login(request, user)
                messages.success(request, "Your account is now verified and active.")
                return redirect("home")
            messages.error(request, "Invalid or expired verification code.")
    else:
        form = OTPVerificationForm(
            initial={"email": ""}
        )

    return render(request, "users/verify_otp.html", {"form": form})


def resend_registration_otp(request):
    user_id = request.session.get("otp_user_id")
    if not user_id:
        messages.error(request, "No pending registration found to resend OTP.")
        return redirect("register")

    user = get_object_or_404(User, id=user_id)
    if user.is_active:
        messages.info(request, "Your account is already active. Please login.")
        return redirect("login")

    _send_registration_otp(request, user)
    messages.success(request, "A new verification code has been sent to your email.")
    return redirect("verify_registration_otp")


def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        selected_role = request.POST.get("selected_role")

        user = authenticate(request, username=email, password=password)

        if user is not None:
            role_map = {
                "Admin": "SUPER_USER",
                "Club": "CLUB_ADMIN",
                "Student": "NORMAL_USER",
            }

            if user.role == role_map.get(selected_role):
                login(request, user)
                messages.success(request, "Successfully logged in.")
                if user.role == "SUPER_USER":
                    return redirect("super_admin_dashboard")
                elif user.role == "CLUB_ADMIN":
                    return redirect("club_admin_dashboard")
                elif user.role == "NORMAL_USER":
                    return redirect("student_dashboard")
                else:
                    return redirect("home")
            else:
                messages.error(
                    request,
                    f"Access Denied: You do not have {selected_role} privileges.",
                )
        else:
            messages.error(request, "Invalid email or password.")

    return render(request, "users/login.html")


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("login")


def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        selected_role = request.POST.get("selected_role")

        user = authenticate(request, username=email, password=password)

        if user is not None:
            role_map = {
                "Admin": "SUPER_USER",
                "Club": "CLUB_ADMIN",
                "Student": "NORMAL_USER",
            }

            if user.role == role_map.get(selected_role):
                login(request, user)
                messages.success(request, "Successfully logged in.")
                if user.role == "SUPER_USER":
                    return redirect("super_admin_dashboard")
                elif user.role == "CLUB_ADMIN":
                    return redirect("club_admin_dashboard")
                elif user.role == "NORMAL_USER":
                    return redirect("student_dashboard")
                else:
                    return redirect("home")
            else:
                messages.error(
                    request,
                    f"Access Denied: You do not have {selected_role} privileges.",
                )
        else:
            messages.error(request, "Invalid email or password.")

    return render(request, "users/login.html")


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("login")