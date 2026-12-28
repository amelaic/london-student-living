from django.shortcuts import get_object_or_404, render
from .models import Residence, Unit


def unit_list_view(request):
    """
    Affiche le catalogue des logements disponibles.
    Permet de filtrer par quartier (borough), par type de logement et par résidence.
    """
    # On récupère uniquement les logements marqués comme disponibles dans des résidences actives
    units = Unit.objects.select_related("residence").filter(
        is_available=True,
        residence__is_active=True,
    )

    # Récupération des filtres éventuellement choisis par l'utilisateur dans l'URL
    selected_borough = request.GET.get("borough", "")
    selected_type = request.GET.get("unit_type", "")
    selected_residence = request.GET.get("residence", "")

    # On applique chaque filtre seulement s'il est renseigné
    if selected_borough:
        units = units.filter(residence__borough=selected_borough)
    if selected_type:
        units = units.filter(unit_type=selected_type)
    if selected_residence:
        units = units.filter(residence_id=selected_residence)

    # Listes pour remplir les menus déroulants des filtres
    boroughs = (
        Residence.objects.filter(is_active=True)
        .exclude(borough="")
        .values_list("borough", flat=True)
        .distinct()
    )
    residences = Residence.objects.filter(is_active=True)
    template = (
        "residences/unit_list_student.html"
        if request.user.is_authenticated
        else "residences/unit_list.html"
    )

    return render(
        request,
        template,
        {
            "units": units,
            "boroughs": boroughs,
            "residences": residences,
            "unit_types": Unit.UnitType.choices,
            "selected_borough": selected_borough,
            "selected_type": selected_type,
            "selected_residence": selected_residence,
        },
    )


def unit_detail_view(request, pk):
    """Affiche la fiche détaillée d'un logement précis."""
    unit = get_object_or_404(Unit.objects.select_related("residence"), pk=pk)
    template = (
        "residences/unit_detail_student.html"
        if request.user.is_authenticated
        else "residences/unit_detail.html"
    )
    return render(request, template, {"unit": unit})