# events/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.utils import timezone
from club.models import Club
from hall.models import Hall

User = get_user_model()


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    organizing_club = models.ForeignKey(
        Club, on_delete=models.CASCADE, related_name="events"
    )
    venue = models.ForeignKey(
        Hall,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events",
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_events",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)],
        help_text="Optional fee for paid event registrations.",
    )

    attendees = models.ManyToManyField(
        User, blank=True, related_name="attending_events"
    )

    @property
    def registered_count(self):
        """Returns the number of student attendees registered for this event."""
        return self.attendees.count()

    @property
    def capacity_left(self):
        """Calculates capacity left: venue capacity minus registered count."""
        if self.venue:
            return max(0, self.venue.capacity - self.registered_count)
        return None

    @property
    def requires_payment(self):
        return self.fee and self.fee > 0

    @property
    def status(self):
        now = timezone.now()
        if now < self.start_time:
            return "upcoming"
        elif self.start_time <= now <= self.end_time:
            return "ongoing"
        else:
            return "completed"


class EventNotification(models.Model):
    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name="notifications"
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="event_notifications"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("event", "user")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} → reminder for {self.event}"


class EventPayment(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("VERIFIED", "Verified"),
        ("FAILED", "Failed"),
    ]

    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name="payments"
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="event_payments"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default="PENDING"
    )
    esewa_txn_id = models.CharField(max_length=120, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("event", "user")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} payment for {self.event.title} ({self.status})"

    @property
    def is_verified(self):
        return self.status == "VERIFIED"


class EventWaitlist(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='waitlist')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='waitlist_entries')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.user} -> {self.event} ({self.created_at})"
