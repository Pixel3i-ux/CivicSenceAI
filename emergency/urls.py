from django.urls import path

from . import views

app_name = "emergency"

urlpatterns = [
    path("", views.report, name="report"),
    path("track/", views.track_lookup, name="track_lookup"),
    path("track/<str:ticket_id>/", views.track, name="track"),
    path("staff/login/", views.staff_login, name="staff_login"),
    path("staff/logout/", views.staff_logout, name="staff_logout"),
    path("staff/", views.dashboard, name="dashboard"),
    path("staff/incidents/<int:incident_id>/", views.incident_detail, name="incident_detail"),
]
