# events/views.py
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode
from urllib.request import urlopen

from django.db.models import Count
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.http import HttpResponseBadRequest

from core.models import EmailSettings
from .models import Event, EventWaitlist, EventNotification, EventPayment
from club.models import Club
from hall.models import Hall, HallBooking
from .forms import EventEditForm


def event_list(request):
    events = Event.objects.filter(start_time__gte=timezone.now())
    return render(request, "events/event_list.html", {"events": events})


from django.db.models import Count


def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    seats_dataset = []
    columns_count = 0
    occupied_count = event.registered_count

    if event.venue:
        hall = event.venue
        total_capacity = hall.capacity
        columns_count = hall.columns

        for index in range(1, total_capacity + 1):
            is_occupied = index <= occupied_count
            seats_dataset.append(
                {
                    "number": index,
                    "is_occupied": is_occupied,
                }
            )

    # Admin-only breakdowns
    dept_breakdown = []
    semester_breakdown = []

    is_admin_view = request.user.is_authenticated and (
        request.user.is_superuser
        or (
            hasattr(request.user, "is_club_admin")
            and request.user.is_club_admin
            and event.created_by == request.user
        )
    )

    if is_admin_view:
        dept_breakdown = (
            event.attendees.values("department")
            .annotate(count=Count("id"))
            .order_by("-count")
        )
        semester_breakdown = (
            event.attendees.values("semester")
            .annotate(count=Count("id"))
            .order_by("semester")
        )

    is_subscribed = False
    payment = None
    if request.user.is_authenticated and not request.user.is_club_admin and not request.user.is_superuser:
        is_subscribed = event.notifications.filter(user=request.user).exists()
        payment = event.payments.filter(user=request.user).first()

    return render(
        request,
        "events/event_detail.html",
        {
            "event": event,
            "seats_dataset": seats_dataset,
            "columns_count": columns_count,
            "occupied_count": occupied_count,
            "is_admin_view": is_admin_view,
            "dept_breakdown": dept_breakdown,
            "semester_breakdown": semester_breakdown,
            "is_subscribed": is_subscribed,
            "payment": payment,
        },
    )


@login_required
def event_toggle_notification(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    existing = EventNotification.objects.filter(event=event, user=request.user).first()

    if existing:
        existing.delete()
        messages.success(request, "Email reminders have been disabled for this event.")
    else:
        EventNotification.objects.create(event=event, user=request.user)
        messages.success(request, "You're subscribed to email reminders for this event.")

        try:
            email_cfg = EmailSettings.objects.order_by("-id").first()
            if email_cfg and not email_cfg.enable_notifications:
                raise RuntimeError("notifications disabled")

            subject = f"Reminder enabled for {event.title}"
            body = (
                f"Hello {request.user.get_full_name() or request.user.username},\n\n"
                f"You've successfully subscribed to reminders for {event.title}. "
                f"We will send you an email before the event begins.\n\n"
                f"Event details:\n"
                f"Title: {event.title}\n"
                f"Starts: {event.start_time.strftime('%Y-%m-%d %H:%M')}\n"
                f"Location: {event.venue.name if event.venue else 'Online'}\n\n"
                f"Thank you."
            )
            from_email = (
                email_cfg.from_address
                if email_cfg and email_cfg.from_address
                else settings.DEFAULT_FROM_EMAIL
            )
            send_mail(subject, body, from_email, [request.user.email], fail_silently=True)
        except Exception:
            pass

    return redirect("event_detail", event_id=event.id)


@login_required
def event_pay(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if not event.requires_payment:
        messages.warning(request, "This event does not require payment.")
        return redirect("event_detail", event_id=event.id)

    if event.attendees.filter(id=request.user.id).exists():
        payment = event.payments.filter(user=request.user, status="VERIFIED").first()
        if payment:
            messages.info(request, "Your registration has already been paid and confirmed.")
        else:
            messages.info(request, "You are already registered for this event.")
        return redirect("event_detail", event_id=event.id)

    if event.capacity_left is not None and event.capacity_left <= 0:
        messages.error(request, "The event is currently full. Payment is not accepted at this time.")
        return redirect("event_detail", event_id=event.id)

    payment, created = EventPayment.objects.get_or_create(
        event=event,
        user=request.user,
        defaults={"amount": event.fee},
    )
    if not created:
        payment.amount = event.fee
        payment.status = payment.status or "PENDING"
        payment.save(update_fields=["amount", "status"])

    if not payment.esewa_txn_id:
        payment.esewa_txn_id = f"EP{payment.id}-{int(timezone.now().timestamp())}"
        payment.save(update_fields=["esewa_txn_id"])

    payment_url = settings.ESEWA_PAYMENT_URL
    callback_url = request.build_absolute_uri(reverse("event_pay_verify", args=[payment.id]))
    cancel_url = request.build_absolute_uri(reverse("event_detail", args=[event.id]))

    return render(
        request,
        "events/event_payment.html",
        {
            "event": event,
            "payment": payment,
            "payment_url": payment_url,
            "merchant_code": settings.ESEWA_MERCHANT_ID,
            "return_url": callback_url,
            "cancel_url": cancel_url,
        },
    )


@login_required
def event_pay_verify(request, payment_id):
    payment = get_object_or_404(EventPayment, id=payment_id, user=request.user)
    pid = request.GET.get("pid")
    ref_id = request.GET.get("refId")
    if not pid or not ref_id:
        return HttpResponseBadRequest("Missing eSewa response parameters.")

    verify_url = settings.ESEWA_VERIFY_URL
    data = urlencode(
        {
            "amt": payment.amount,
            "scd": settings.ESEWA_MERCHANT_ID,
            "pid": pid,
            "rid": ref_id,
        }
    ).encode()

    try:
        response = urlopen(verify_url, data=data)
        result = response.read().decode("utf-8")
    except Exception:
        payment.status = "FAILED"
        payment.save(update_fields=["status"])
        messages.error(request, "Payment verification failed. Please try again.")
        return redirect("event_detail", event_id=payment.event.id)

    if "Success" in result or "success" in result:
        payment.status = "VERIFIED"
        payment.esewa_txn_id = pid
        payment.save(update_fields=["status", "esewa_txn_id"])
        event = payment.event
        if event.capacity_left is None or event.capacity_left > 0:
            event.attendees.add(request.user)
            EventWaitlist.objects.filter(event=event, user=request.user).delete()
            messages.success(request, "Payment verified and registration confirmed for the event.")
        else:
            payment.status = "FAILED"
            payment.save(update_fields=["status"])
            messages.error(request, "The event filled while payment was processed. Please contact the organizer.")
    else:
        payment.status = "FAILED"
        payment.save(update_fields=["status"])
        messages.error(request, "Payment could not be verified. Please try again.")

    return redirect("event_detail", event_id=payment.event.id)


@login_required
def event_create(request):
    if not (request.user.is_club_admin or request.user.is_superuser):
        messages.error(
            request,
            "Unauthorized. Only Club Admins or Superusers can create events.",
        )
        return redirect("event_list")

    if request.user.is_superuser:
        approved_bookings = HallBooking.objects.filter(status="APPROVED")
    else:
        approved_bookings = HallBooking.objects.filter(
            club_admin=request.user, status="APPROVED"
        )

    if request.method == "POST":
        title = request.POST.get("title")
        description = request.POST.get("description")
        club_id = request.POST.get("club")
        booking_id = request.POST.get("approved_booking")

        club = get_object_or_404(Club, id=club_id)

        if booking_id:
            booking = get_object_or_404(HallBooking, id=booking_id)
            hall = booking.hall
            start_time = booking.start_time
            end_time = booking.end_time
        else:
            hall_id = request.POST.get("hall")
            hall = (
                Hall.objects.filter(id=hall_id).first()
                if isinstance(hall_id, int)
                else None
            )
            start_time = request.POST.get("start_time")
            end_time = request.POST.get("end_time")

        fee = 0
        fee_value = request.POST.get("fee", "0").strip()
        try:
            fee = Decimal(fee_value)
        except (InvalidOperation, TypeError):
            fee = Decimal("0.00")

        Event.objects.create(
            title=title,
            description=description,
            organizing_club=club,
            venue=hall,
            start_time=start_time,
            end_time=end_time,
            created_by=request.user,
            fee=fee,
        )
        messages.success(request, f"Event '{title}' has been successfully scheduled!")
        return redirect("event_list")

    clubs = Club.objects.all()
    halls = Hall.objects.all()
    club_admin = Club.objects.filter(admin=request.user).first()
    return render(
        request,
        "events/event_form.html",
        {
            "clubs": clubs,
            "club_admin": club_admin,
            "halls": halls,
            "approved_bookings": approved_bookings,
        },
    )


@login_required
def event_toggle_attendance(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if request.user.is_club_admin or request.user.is_superuser:
        messages.error(
            request,
            "Management roles cannot join events as standard attendees.",
        )
        return redirect("event_detail", event_id=event.id)

    if not event.attendees.filter(id=request.user.id).exists() and event.requires_payment:
        paid = event.payments.filter(user=request.user, status="VERIFIED").exists()
        if not paid:
            messages.warning(
                request,
                "This event requires payment before registration. Please complete the payment to reserve your spot.",
            )
            return redirect("event_pay", event_id=event.id)

    if event.attendees.filter(id=request.user.id).exists():
        # Remove attendee and promote from waitlist if present
        event.attendees.remove(request.user)
        messages.info(request, "You dropped your reservation for this event.")

        # Promote next user from waitlist if capacity allows
        if event.capacity_left is not None and event.capacity_left > 0:
            next_entry = EventWaitlist.objects.filter(event=event).order_by('created_at').first()
            if next_entry:
                event.attendees.add(next_entry.user)
                # send a templated notification email if enabled
                try:
                    email_cfg = EmailSettings.objects.order_by("-id").first()
                    if email_cfg and not email_cfg.enable_notifications:
                        raise RuntimeError("notifications disabled")

                    context = {
                        "user": next_entry.user,
                        "event": event,
                        "site_url": request.build_absolute_uri("/"),
                    }

                    subject = f"You're confirmed for {event.title}"
                    text_body = render_to_string("emails/waitlist_promotion.txt", context)
                    html_body = render_to_string("emails/waitlist_promotion.html", context)

                    from_email = (
                        email_cfg.from_address
                        if email_cfg and email_cfg.from_address
                        else settings.DEFAULT_FROM_EMAIL
                    )

                    msg = EmailMultiAlternatives(subject, text_body, from_email, [next_entry.user.email])
                    msg.attach_alternative(html_body, "text/html")
                    msg.send(fail_silently=True)
                except Exception:
                    # silent failure — don't block user flow if email not configured
                    pass
                messages.success(request, f"{next_entry.user.get_full_name() or next_entry.user.username} has been moved from the waitlist to confirmed.")
                next_entry.delete()
    else:
        # Attempt to register; if no capacity, add to waitlist
        if event.venue and event.capacity_left is not None and event.capacity_left <= 0:
            # already full — add to waitlist if not already
            already = EventWaitlist.objects.filter(event=event, user=request.user).exists()
            if not already:
                EventWaitlist.objects.create(event=event, user=request.user)
                messages.info(request, "Event is full — you've been added to the waitlist.")
            else:
                messages.info(request, "You're already on the waitlist for this event.")
        else:
            event.attendees.add(request.user)
            # If the user had a waitlist entry, remove it
            EventWaitlist.objects.filter(event=event, user=request.user).delete()
            messages.success(request, "You have successfully registered for this event!")

    return redirect("event_detail", event_id=event.id)


@login_required
def export_attendees_csv(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    # only event creator or superuser can export
    if not (request.user.is_superuser or (hasattr(request.user, 'is_club_admin') and request.user.is_club_admin and event.created_by == request.user)):
        raise PermissionDenied

    import csv
    from django.http import HttpResponse

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="attendees_event_{event.id}.csv"'

    writer = csv.writer(response)
    writer.writerow(['#', 'Full Name', 'Username', 'Email', 'Joined At'])
    for i, u in enumerate(event.attendees.all(), start=1):
        writer.writerow([i, u.get_full_name() or u.username, u.username, u.email or '', ''])

    return response


@login_required
def event_edit(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    # Only the club admin who created the event may edit it
    if not (hasattr(request.user, "is_club_admin") and request.user.is_club_admin):
        raise PermissionDenied
    if event.created_by != request.user:
        raise PermissionDenied

    if request.method == "POST":
        form = EventEditForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, "Event updated successfully.")
            return redirect("event_detail", event_id=event.id)
        # Fall through to re-render with errors
    else:
        form = EventEditForm(instance=event)

    return render(
        request,
        "events/event_edit.html",
        {
            "form": form,
            "event": event,
        },
    )


@login_required
@require_POST
def event_delete(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    is_creator_admin = (
        hasattr(request.user, "is_club_admin")
        and request.user.is_club_admin
        and event.created_by == request.user
    )

    if not (request.user.is_superuser or is_creator_admin):
        raise PermissionDenied

    event_title = event.title
    event.delete()

    messages.success(request, f'"{event_title}" has been permanently deleted.')
    return redirect("event_list")
