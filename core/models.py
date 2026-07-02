from django.db import models


class EmailSettings(models.Model):
    """Simple admin-editable email configuration.

    Install one row via the admin UI to override default from-address
    and enable/disable notification sending for waitlist promotions.
    """

    from_address = models.EmailField(blank=True, null=True)
    enable_notifications = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Email Settings"
        verbose_name_plural = "Email Settings"

    def __str__(self):
        return f"Email settings (enabled={self.enable_notifications})"
