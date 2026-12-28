from django.urls import path
from . import views

app_name = "applications"

urlpatterns = [
    path("mes-candidatures/", views.student_applications_list, name="student_list"),
    path("nouvelle/", views.create_application_view, name="create"),
    path("notifications/", views.student_notifications_view, name="notifications"),
]