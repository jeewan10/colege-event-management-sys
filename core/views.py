from django.shortcuts import render, redirect
from django.utils import timezone
from club.models import Club
from events.models import Event

def home(request):
    if request.user.is_authenticated:
        if request.user.is_superuser or getattr(request.user, 'role', '') == 'SUPER_USER':
            return redirect('super_admin_dashboard')
        elif getattr(request.user, 'role', '') == 'CLUB_ADMIN':
            return redirect('club_admin_dashboard')
        else:
            return redirect('student_dashboard')

    featured_clubs = Club.objects.all().order_by('-created_at')[:3]
    upcoming_events = Event.objects.filter(start_time__gte=timezone.now()).order_by('start_time')[:3]
    
    context = {
        'featured_clubs': featured_clubs,
        'upcoming_events': upcoming_events,
    }
    return render(request, "users/home.html", context)
