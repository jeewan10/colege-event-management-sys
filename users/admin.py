from django.contrib import admin

from .models import RegistrationOTP, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("email", "full_name", "role", "is_active", "is_staff")
    search_fields = ("email", "full_name", "phone_number")
    list_filter = ("role", "is_active")


@admin.register(RegistrationOTP)
class RegistrationOTPAdmin(admin.ModelAdmin):
    list_display = ("user", "code", "purpose", "expires_at", "used")
    search_fields = ("user__email", "code")
    list_filter = ("purpose", "used")
    readonly_fields = ("created_at",)
