from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.contrib import messages
from hall.models import Hall, HallBooking
from events.models import Event, EventNotification
from club.models import Club

User = get_user_model()


@login_required
def student_dashboard(request):
    now = timezone.now()
    all_clubs = Club.objects.all().order_by("name")
    all_events = Event.objects.filter(end_time__gte=now)
    # metrics for the student dashboard
    total_events_count = all_events.count()
    total_clubs_count = all_clubs.count()

    joined_events = request.user.attending_events.filter(end_time__gte=now).order_by("start_time")
    upcoming_events = request.user.attending_events.filter(start_time__gte=now).order_by("start_time")
    current_events = request.user.attending_events.filter(start_time__lte=now, end_time__gte=now).order_by("start_time")
    past_events = request.user.attending_events.filter(end_time__lt=now).order_by("-end_time")
    joined_event_ids = list(joined_events.values_list("id", flat=True))
    joined_count = joined_events.count()
    history_count = past_events.count()

    return render(
        request,
        "dashboard/student.html",
        {
            "all_clubs": all_clubs,
            "all_events": all_events,
            "total_events_count": total_events_count,
            "total_clubs_count": total_clubs_count,
            "joined_event_ids": joined_event_ids,
            "joined_count": joined_count,
            "joined_events": joined_events,
            "upcoming_events": upcoming_events,
            "current_events": current_events,
            "past_events": past_events,
            "history_count": history_count,
        },
    )


@login_required
def club_admin_dashboard(request):
    if getattr(request.user, "role", "") != "CLUB_ADMIN":
        messages.error(request, "Access denied.")
        return redirect("home")

    now = timezone.now()
    managed_club = Club.objects.filter(admin=request.user).first()

    my_bookings = HallBooking.objects.filter(club_admin=request.user).order_by(
        "-start_time"
    )
    all_halls = Hall.objects.all()
    all_clubs = Club.objects.all().order_by("name")
    campus_events = Event.objects.filter(end_time__gte=now)
    all_events = campus_events.exclude(created_by=request.user)
    events = Event.objects.filter(created_by=request.user).order_by("-start_time")

    pending_bookings_count = my_bookings.filter(status="PENDING").count()
    active_events_count = campus_events.count()
    upcoming_event_count = campus_events.filter(start_time__gt=now).count()
    live_event_count = campus_events.filter(start_time__lte=now, end_time__gte=now).count()
    managed_events_count = events.count()
    upcoming_paid_events_count = events.filter(fee__gt=0, start_time__gt=now).count()
    notification_subscriptions = EventNotification.objects.filter(event__created_by=request.user).count()
    all_halls_count = all_halls.count()
    all_clubs_count = all_clubs.count()

    return render(
        request,
        "dashboard/club_admin.html",
        {
            "managed_club": managed_club,
            "my_bookings": my_bookings,
            "all_halls": all_halls,
            "all_events": all_events,
            "campus_events_count": active_events_count,
            "all_clubs": all_clubs,
            "events_by_me": events,
            "pending_bookings_count": pending_bookings_count,
            "active_events_count": active_events_count,
            "upcoming_event_count": upcoming_event_count,
            "live_event_count": live_event_count,
            "managed_events_count": managed_events_count,
            "upcoming_paid_events_count": upcoming_paid_events_count,
            "notification_subscriptions": notification_subscriptions,
            "all_halls_count": all_halls_count,
            "all_clubs_count": all_clubs_count,
        },
    )


@login_required
def super_admin_dashboard(request):
    if not (
        request.user.is_superuser or getattr(request.user, "role", "") == "SUPER_USER"
    ):
        messages.error(request, "Access denied.")
        return redirect("home")

    if request.method == "POST":
        booking_id = request.POST.get("booking_id")
        action = request.POST.get("action")
        feedback = request.POST.get("suggestions", "").strip()

        booking = get_object_or_404(HallBooking, id=booking_id)

        if action == "APPROVE":
            booking.status = "APPROVED"
            booking.admin_suggestions = feedback
            messages.success(request, f"Booking for '{booking.event_title}' approved.")
        elif action == "DECLINE":
            booking.status = "REJECTED"
            booking.admin_suggestions = feedback
            messages.warning(request, f"Booking for '{booking.event_title}' rejected.")
        elif action == "SUGGEST":
            booking.admin_suggestions = feedback
            messages.info(request, "Suggestions attached to booking request.")

        booking.save()
        return redirect("super_admin_dashboard")

    pending_bookings = HallBooking.objects.filter(status="PENDING").order_by(
        "start_time"
    )
    all_clubs = Club.objects.all()
    total_users_count = User.objects.count()
    all_halls = Hall.objects.all()
    users = User.objects.order_by("-date_joined")[:5]

    return render(
        request,
        "dashboard/super_admin.html",
        {
            "pending_bookings": pending_bookings,
            "all_clubs": all_clubs,
            "total_users_count": total_users_count,
            "all_halls": all_halls,
            "users": users,
        },
    )
