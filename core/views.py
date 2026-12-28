from django.shortcuts import render
from residences.models import Unit


def home(request):
    """Affiche la page d'accueil avec 3 logements disponibles mis en avant."""
    featured_units = (
        Unit.objects.select_related("residence")
        .filter(is_available=True, residence__is_active=True)[:3]
    )
    return render(request, "core/home.html", {"featured_units": featured_units})