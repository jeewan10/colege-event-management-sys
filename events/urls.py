# events/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("", views.event_list, name="event_list"),
    path("create/", views.event_create, name="event_create"),
    path("<int:event_id>/pay/", views.event_pay, name="event_pay"),
    path("pay/verify/<int:payment_id>/", views.event_pay_verify, name="event_pay_verify"),
    path("<int:event_id>/notify/", views.event_toggle_notification, name="event_toggle_notification"),
    path("<int:event_id>/", views.event_detail, name="event_detail"),
    path(
        "<int:event_id>/toggle-attendance/",
        views.event_toggle_attendance,
        name="event_toggle_attendance",
    ),
    path("<int:event_id>/export_attendees/", views.export_attendees_csv, name="export_attendees_csv"),
    path("events/<int:event_id>/edit/", views.event_edit, name="event_edit"),
    path("events/<int:event_id>/delete/", views.event_delete, name="event_delete"),
]
