from django.contrib import admin

from .models import Event, EventWaitlist


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "organizing_club", "start_time", "end_time", "created_by")
    list_filter = ("organizing_club",)
    search_fields = ("title", "description", "created_by__email")


@admin.register(EventWaitlist)
class EventWaitlistAdmin(admin.ModelAdmin):
    list_display = ("event", "user", "created_at", "position")
    search_fields = ("event__title", "user__email")
    actions = ["promote_selected_to_attendees"]

    def position(self, obj):
        return obj.event.waitlist.order_by("created_at").filter(created_at__lte=obj.created_at).count()
    position.short_description = "Waitlist position"

    def promote_selected_to_attendees(self, request, queryset):
        for waitlist_item in queryset:
            event = waitlist_item.event
            if not event.attendees.filter(id=waitlist_item.user.id).exists():
                event.attendees.add(waitlist_item.user)
            waitlist_item.delete()
        self.message_user(request, "Selected waitlist entries have been moved to attendees.")

    promote_selected_to_attendees.short_description = "Promote selected waitlist users to attendees"
