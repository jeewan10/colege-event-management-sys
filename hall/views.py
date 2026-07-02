from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse
from django.conf import settings
from django.http import HttpResponseBadRequest
from urllib.parse import urlencode
from urllib.request import urlopen
from .models import Hall, HallBooking
from datetime import datetime, time


def hall_schedule(request):
    halls = Hall.objects.all()

    date_str = request.GET.get("date")
    if date_str:
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            target_date = timezone.now().date()
    else:
        target_date = timezone.now().date()

    start_of_day = timezone.make_aware(datetime.combine(target_date, time.min))
    end_of_day = timezone.make_aware(datetime.combine(target_date, time.max))

    todays_bookings = HallBooking.objects.filter(
        status="APPROVED", start_time__lt=end_of_day, end_time__gt=start_of_day
    )

    for hall in halls:
        hall.todays_slots = [
            b for b in todays_bookings if b.hall_id == hall.id
        ]

    return render(
        request,
        "hall/schedule.html",
        {
            "halls": halls,
            "target_date": target_date,
            "today_str": target_date.strftime("%Y-%m-%d"),
        },
    )


def hall_detail(request, slug):
    hall = get_object_or_404(Hall, slug=slug)

    upcoming_events = HallBooking.objects.filter(
        hall=hall, status="APPROVED", end_time__gte=timezone.now()
    ).order_by("start_time")

    total_capacity = hall.capacity
    columns_count = hall.columns

    # Dynamic seat compilation logic tracking individual layout indices
    seats_dataset = []
    for index in range(1, total_capacity + 1):
        is_accessible = False
        # If the seat falls anywhere within the second-to-last structural row array row index block, flag it
        if total_capacity > (columns_count * 2) and (
            total_capacity - (columns_count * 2)
            < index
            <= total_capacity - columns_count
        ):
            if index % columns_count == 1 or index % columns_count == 0:
                is_accessible = True

        seats_dataset.append({"number": index, "is_accessible": is_accessible})

    return render(
        request,
        "hall/hall_detail.html",
        {
            "hall": hall,
            "upcoming_events": upcoming_events,
            "seats_dataset": seats_dataset,
            "columns_count": columns_count,
        },
    )


@login_required
def request_booking(request):
    if not request.user.is_club_admin:
        messages.error(
            request,
            "Access denied. Only Club Admins can request hall bookings.",
        )
        return redirect("hall_schedule")

    if request.method == "POST":
        hall_id = request.POST.get("hall")
        hall = get_object_or_404(Hall, id=hall_id)

        try:
            start_time = timezone.make_aware(
                datetime.strptime(
                    request.POST.get("start_time"), "%Y-%m-%dT%H:%M"
                )
            )
            end_time = timezone.make_aware(
                datetime.strptime(
                    request.POST.get("end_time"), "%Y-%m-%dT%H:%M"
                )
            )
        except ValueError:
            messages.error(request, "Invalid date format submitted.")
            return redirect("request_booking")

        if start_time >= end_time:
            messages.error(request, "End time must be after the start time.")
            return redirect("request_booking")

        overlap = HallBooking.objects.filter(
            hall=hall,
            status="APPROVED",
            start_time__lt=end_time,
            end_time__gt=start_time,
        ).exists()

        if overlap:
            messages.error(
                request,
                f"Conflict: {hall.name} is already booked during this timeframe.",
            )
            return redirect("request_booking")

        booking = HallBooking.objects.create(
            hall=hall,
            club_admin=request.user,
            event_title=request.POST.get("title"),
            event_description=request.POST.get("description"),
            expected_participants=request.POST.get("participants"),
            event_type=request.POST.get("event_type"),
            start_time=start_time,
            end_time=end_time,
            status="PENDING",
            payment_status="PENDING",
        )
        return redirect("esewa_payment", booking_id=booking.id)

    halls = Hall.objects.all()
    return render(request, "hall/request_form.html", {"halls": halls})


@login_required
def esewa_payment(request, booking_id):
    booking = get_object_or_404(HallBooking, id=booking_id, club_admin=request.user)
    if booking.payment_status == "VERIFIED":
        messages.info(request, "Payment already verified for this booking request.")
        return redirect("hall_detail", slug=booking.hall.slug)

    payment_url = settings.ESEWA_PAYMENT_URL
    callback_url = request.build_absolute_uri(reverse("esewa_verify", args=[booking.id]))
    cancel_url = request.build_absolute_uri(reverse("hall_schedule"))
    merchant_code = settings.ESEWA_MERCHANT_ID

    # Generate a unique transaction identifier for eSewa.
    pid = f"HB{booking.id}-{int(timezone.now().timestamp())}"
    booking.esewa_txn_id = pid
    booking.save(update_fields=["esewa_txn_id"])

    return render(
        request,
        "hall/esewa_payment.html",
        {
            "booking": booking,
            "payment_url": payment_url,
            "merchant_code": merchant_code,
            "return_url": callback_url,
            "cancel_url": cancel_url,
        },
    )


@login_required
def esewa_verify(request, booking_id):
    booking = get_object_or_404(HallBooking, id=booking_id)
    pid = request.GET.get("pid")
    ref_id = request.GET.get("refId")
    if not pid or not ref_id:
        return HttpResponseBadRequest("Missing eSewa response parameters.")

    verify_url = settings.ESEWA_VERIFY_URL
    data = urlencode(
        {
            "amt": booking.booking_fee,
            "scd": settings.ESEWA_MERCHANT_ID,
            "pid": pid,
            "rid": ref_id,
        }
    ).encode()

    try:
        response = urlopen(verify_url, data=data)
        result = response.read().decode("utf-8")
    except Exception:
        booking.payment_status = "FAILED"
        booking.save(update_fields=["payment_status"])
        messages.error(request, "Payment verification failed. Please try again.")
        return redirect("hall_detail", slug=booking.hall.slug)

    if "Success" in result or "success" in result:
        booking.payment_status = "VERIFIED"
        booking.esewa_txn_id = pid
        booking.save(update_fields=["payment_status", "esewa_txn_id"])
        messages.success(request, "Payment verified successfully. Your booking request is pending approval.")
    else:
        booking.payment_status = "FAILED"
        booking.save(update_fields=["payment_status"])
        messages.error(request, "Payment could not be verified. Please retry.")

    return redirect("hall_detail", slug=booking.hall.slug)


# NEW VIEW: Super Admin dashboard to review pending requests
@login_required
@user_passes_test(lambda u: u.is_superuser)
def pending_bookings(request):
    bookings = HallBooking.objects.filter(status="PENDING").order_by(
        "start_time"
    )
    return render(
        request, "hall/pending_bookings.html", {"bookings": bookings}
    )


# NEW VIEW: Super Admin execution to approve/reject requests
@login_required
@user_passes_test(lambda u: u.is_superuser)
def review_booking(request, booking_id, action):
    booking = get_object_or_404(HallBooking, id=booking_id)
    suggestions = ""
    if request.method == "POST":
        suggestions = request.POST.get("suggestions", "").strip()

    if action == "approve":
        booking.status = "APPROVED"
        booking.admin_suggestions = suggestions
        messages.success(
            request, f"Booking for '{booking.event_title}' approved."
        )
    elif action == "reject":
        booking.status = "REJECTED"
        booking.admin_suggestions = suggestions
        messages.error(
            request, f"Booking for '{booking.event_title}' rejected."
        )
    booking.save()
    return redirect("pending_bookings")
