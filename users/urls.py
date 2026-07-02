from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from . import views
from .dashboard import views as dashboard_views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("verify-otp/", views.verify_registration_otp, name="verify_registration_otp"),
    path("resend-otp/", views.resend_registration_otp, name="resend_registration_otp"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="users/password_reset_form.html",
            email_template_name="emails/password_reset_email.html",
            subject_template_name="emails/password_reset_subject.txt",
            success_url=reverse_lazy("password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="users/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset-confirm/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="users/password_reset_confirm.html",
            success_url=reverse_lazy("password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "password-reset-complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="users/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),

    path("dashboard/student/", dashboard_views.student_dashboard, name="student_dashboard"),
    path("dashboard/club_admin/", dashboard_views.club_admin_dashboard, name="club_admin_dashboard"),
    path("dashboard/super_admin/", dashboard_views.super_admin_dashboard, name="super_admin_dashboard"),
]
