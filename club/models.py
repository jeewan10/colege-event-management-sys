from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings


class User(AbstractUser):
    # The attribute separating normal students from designated club administrators
    is_club_admin = models.BooleanField(default=False)

    def __str__(self):
        return (
            f"{self.username} ({'Admin' if self.is_club_admin else 'Student'})"
        )


class Club(models.Model):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField()
    logo = models.ImageField(
        upload_to="club_logos/",
        blank=True,
        null=True,
    )

    # Linked to your user model. Set by superusers.
    admin = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_club",
    )

    # Store normal users who choose to join this club
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="joined_clubs"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
