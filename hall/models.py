from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.core.exceptions import ValidationError


class Hall(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    capacity = models.PositiveIntegerField(
        help_text="Total seating capacity of the hall."
    )
    rows = models.PositiveIntegerField(
        default=10, help_text="Number of horizontal rows."
    )
    columns = models.PositiveIntegerField(
        default=12, help_text="Number of seats per row (vertical columns)."
    )
    location = models.CharField(max_length=255)

    def clean(self):
        super().clean()
        # Enforce that structural matrix dimensions perfectly match total capacity
        if self.rows * self.columns != self.capacity:
            raise ValidationError(
                {
                    "capacity": f"Capacity mismatch! Rows ({self.rows}) × Columns ({self.columns}) must equal Total Capacity ({self.capacity}). Currently equals {self.rows * self.columns}."
                }
            )

    def save(self, *args, **kwargs):
        self.full_clean()  # Force validation checklist execution before writing to DB
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class HallBooking(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Approval"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    hall = models.ForeignKey(
        Hall, on_delete=models.CASCADE, related_name="bookings"
    )
    club_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE
    )
    event_title = models.CharField(max_length=200)
    event_description = models.TextField()
    expected_participants = models.PositiveIntegerField()
    event_type = models.CharField(max_length=100)

    start_time = models.DateTimeField()
    end_time = models.DateTimeField()

    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.PENDING
    )
    booking_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=500.00,
        help_text="Standard reservation fee charged through eSewa.",
    )
    payment_status = models.CharField(
        max_length=15,
        choices=[
            ("PENDING", "Pending Payment"),
            ("VERIFIED", "Verified"),
            ("FAILED", "Failed"),
        ],
        default="PENDING",
    )
    esewa_txn_id = models.CharField(max_length=120, blank=True, null=True)
    admin_suggestions = models.TextField(
        blank=True,
        null=True,
        help_text="Suggestions or reasons for approval/rejection from the Super Admin."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start_time"]

    def __str__(self):
        return f"{self.event_title} - {self.hall.name} ({self.status})"
