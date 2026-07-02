# hall/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("schedule/", views.hall_schedule, name="hall_schedule"),
    path("request/", views.request_booking, name="request_booking"),
    path("payment/<int:booking_id>/", views.esewa_payment, name="esewa_payment"),
    path("payment/verify/<int:booking_id>/", views.esewa_verify, name="esewa_verify"),
    path("manage/pending/", views.pending_bookings, name="pending_bookings"),
    path(
        "manage/review/<int:booking_id>/<str:action>/",
        views.review_booking,
        name="review_booking",
    ),
    path("<slug:slug>/", views.hall_detail, name="hall_detail"),
]
