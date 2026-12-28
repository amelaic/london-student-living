from django.urls import path
from . import views

app_name = "residences"

urlpatterns = [
    path("", views.unit_list_view, name="unit_list"),
    path("logement/<int:pk>/", views.unit_detail_view, name="unit_detail"),
]