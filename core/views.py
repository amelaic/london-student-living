from django.shortcuts import render

# Create your views here.
from django.shortcuts import render


def home(request):
    steps = [
        ("01", "Découvrir", "Explorez nos résidences à Londres selon le quartier, le budget et le type de logement."),
        ("02", "Candidater", "Déposez votre dossier étudiant, vos préférences et vos documents justificatifs."),
        ("03", "Valider l'offre", "Recevez une proposition d'un agent, acceptez-la et signez votre accord d'occupation."),
        ("04", "emménager", "Suivez vos paiements, états des lieux, réservations d'espaces et demandes de maintenance."),
    ]
    return render(request, "core/home.html", {"steps": steps})