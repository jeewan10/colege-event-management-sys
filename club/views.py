from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone

from .models import Club
from users.models import User
from .forms import ClubUpdateForm


@login_required
def club_update(request, club_id):
    club = get_object_or_404(Club, id=club_id)

    if club.admin != request.user and not request.user.is_superuser:
        messages.error(
            request, "You do not have permission to edit this club."
        )
        return redirect("guest_home")

    if request.method == "POST":
        form = ClubUpdateForm(request.POST, request.FILES, instance=club)
        if form.is_valid():
            form.save()
            messages.success(
                request, f"'{club.name}' profile updated successfully."
            )
            return redirect("club_admin_dashboard")
    else:
        form = ClubUpdateForm(instance=club)

    return render(
        request, "clubs/club_update.html", {"form": form, "club": club}
    )


def is_superuser(user):
    return user.is_superuser


def club_list(request):
    clubs = Club.objects.all().select_related("admin")
    return render(request, "clubs/club_list.html", {"clubs": clubs})

def club_detail(request, club_id):
    club = get_object_or_404(Club, id=club_id)
    events = club.events.all().order_by("-start_time")
    is_member = False

    if request.user.is_authenticated:
        is_member = club.members.filter(id=request.user.id).exists()

    # NEW CODE
    now = timezone.now()
    upcoming_events_count = events.filter(start_time__gt=now).count()
    completed_events_count = events.filter(end_time__lt=now).count()

    context = {
        "club": club,
        "is_member": is_member,
        "events": events,
        "current_time": now,

        # ADD THESE TWO LINES
        "upcoming_events_count": upcoming_events_count,
        "completed_events_count": completed_events_count,
    }

    return render(request, "clubs/club_detail.html", context)


@login_required
@user_passes_test(is_superuser)
def club_create(request):
    if request.method == "POST":
        name = request.POST.get("name")
        description = request.POST.get("description")

        if Club.objects.filter(name__iexact=name).exists():
            messages.error(request, "A club with this name already exists.")
        else:
            Club.objects.create(name=name, description=description)
            messages.success(
                request, f"Successfully established the '{name}' portal!"
            )
            return redirect("club_list")

    return render(request, "clubs/club_form.html")


@login_required
def club_join_toggle(request, club_id):
    club = get_object_or_404(Club, id=club_id)

    if request.user.is_club_admin or request.user.is_superuser:
        messages.error(
            request,
            "Management accounts cannot sign up as regular club members.",
        )
        return redirect("club_detail", club_id=club.id)

    if club.members.filter(id=request.user.id).exists():
        club.members.remove(request.user)
        messages.info(request, f"You left {club.name}.")
    else:
        club.members.add(request.user)
        messages.success(request, f"Welcome to the {club.name}!")

    return redirect("club_detail", club_id=club.id)


@login_required
@user_passes_test(is_superuser)
def club_assign_admin(request, club_id):
    club = get_object_or_404(Club, id=club_id)

    if request.method == "POST":
        user_id = request.POST.get("user_id")
        target_user = get_object_or_404(User, id=user_id)

        if club.admin:
            old_admin = club.admin
            old_admin.is_club_admin = False
            old_admin.save()

        target_user.is_club_admin = True
        target_user.save()

        club.admin = target_user
        club.save()

        messages.success(
            request,
            f"{target_user.username} has been appointed manager of {club.name}.",
        )
        return redirect("club_detail", club_id=club.id)

    eligible_users = User.objects.all().filter(is_superuser=False)
    return render(
        request,
        "clubs/assign_admin.html",
        {"club": club, "eligible_users": eligible_users},
    )
