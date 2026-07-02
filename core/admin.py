from django.contrib import admin
from .models import EmailSettings


@admin.register(EmailSettings)
class EmailSettingsAdmin(admin.ModelAdmin):
    list_display = ("from_address", "enable_notifications")
    ordering = ("-id",)
