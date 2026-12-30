from django.shortcuts import render
from residences.models import Residence, Unit, University


def home(request):
    """Affiche la page d'accueil avec les logements disponibles et les infos réelles du site."""
    available_units_qs = (
        Unit.objects.select_related("residence")
        .filter(is_available=True, residence__is_active=True)
    )
    featured_units = list(available_units_qs[:3])
    active_residences = Residence.objects.filter(is_active=True)

    context = {
        "featured_units": featured_units,
        "residence_count": active_residences.count(),
        "available_units_count": available_units_qs.count(),
        "unit_types": Unit.UnitType.choices,
        "universities": University.objects.all()[:6],
    }
    return render(request, "core/home.html", context)
