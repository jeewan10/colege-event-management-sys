from django.contrib import admin
from .models import Hall, HallBooking


@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ("name", "capacity", "rows", "columns", "location")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "location")

    fieldsets = (
        ("Basic Information", {"fields": ("name", "slug", "location")}),
        (
            "Seating Matrix Structure Configuration",
            {
                "fields": ("capacity", "rows", "columns"),
                "description": "Ensure that Rows multiplied by Columns exactly equals the Total Capacity parameter value.",
            },
        ),
    )


@admin.register(HallBooking)
class HallBookingAdmin(admin.ModelAdmin):
    list_display = (
        "event_title",
        "hall",
        "start_time",
        "end_time",
        "status",
        "payment_status",
        "booking_fee",
    )
    list_filter = ("status", "payment_status", "hall")
    search_fields = ("event_title", "club_admin__email", "hall__name")
    actions = ["approve_bookings", "reject_bookings", "mark_payment_verified"]

    def approve_bookings(self, request, queryset):
        queryset.update(status="APPROVED")

    approve_bookings.short_description = "Approve selected hall requests"

    def reject_bookings(self, request, queryset):
        queryset.update(status="REJECTED")

    reject_bookings.short_description = "Reject selected hall requests"

    def mark_payment_verified(self, request, queryset):
        queryset.update(payment_status="VERIFIED")

    mark_payment_verified.short_description = "Mark selected payments as verified"
