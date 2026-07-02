from django.urls import path
from . import views

urlpatterns = [
    path('', views.club_list, name='club_list'),
    path('create/', views.club_create, name='club_create'),
    path('<int:club_id>/', views.club_detail, name='club_detail'),
    path('<int:club_id>/toggle-membership/', views.club_join_toggle, name='club_join_toggle'),
    path('<int:club_id>/assign-admin/', views.club_assign_admin, name='club_assign_admin'),
    path("<int:club_id>/update", views.club_update, name="club_update")
]