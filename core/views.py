from django.shortcuts import render
from residences.models import Residence, Unit, University


def home(request):
    """Affiche la page d'accueil avec des exemples de logements et les infos réelles du site."""
    available_units_qs = (
        Unit.objects.select_related("residence")
        .filter(is_available=True, residence__is_active=True)
    )
    featured_units = list(available_units_qs[:3])
    active_residences = Residence.objects.filter(is_active=True)
    user = request.user
    is_agent_view = user.is_authenticated and (user.is_agent or user.is_superuser)
    can_apply = user.is_authenticated and user.is_student and not user.is_superuser

    context = {
        "featured_units": featured_units,
        "residence_count": active_residences.count(),
        "available_units_count": available_units_qs.count(),
        "unit_types": Unit.UnitType.choices,
        "universities": University.objects.all()[:6],
        "is_agent_view": is_agent_view,
        "can_apply": can_apply,
    }
    return render(request, "core/home.html", context)
