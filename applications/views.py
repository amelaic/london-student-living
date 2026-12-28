from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from accounts.models import User
from .forms import ApplicationForm, ApplicationPreferenceFormSet
from .models import ApplicationStatusHistory, Notification


@login_required
def student_applications_list(request):
    """Affiche la liste des candidatures de l'étudiant connecté et leur statut."""
    if request.user.user_type != User.UserType.STUDENT:
        return redirect("accounts:agent_dashboard")

    # Récupère uniquement les candidatures de cet étudiant
    applications = request.user.student_profile.applications.prefetch_related("preferences")
    return render(
        request,
        "applications/student_list.html",
        {"applications": applications},
    )


@login_required
def create_application_view(request):
    """Permet à l'étudiant de déposer une nouvelle candidature avec ses vœux classés."""
    if request.user.user_type != User.UserType.STUDENT:
        return redirect("accounts:agent_dashboard")

    profile = request.user.student_profile

    if request.method == "POST":
        form = ApplicationForm(request.POST)
        formset = ApplicationPreferenceFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            # 1. On sauvegarde la candidature en l'associant à l'étudiant
            application = form.save(commit=False)
            application.student = profile
            application.save()

            # 2. On relie les vœux classés à la candidature fraîchement créée
            formset.instance = application
            formset.save()

            # 3. On enregistre la première entrée dans l'historique de statut
            ApplicationStatusHistory.objects.create(
                application=application,
                old_status="",
                new_status=application.status,
                reason="Dépôt initial par l'étudiant",
                changed_by=request.user,
            )

            messages.success(request, f"Votre candidature #{application.pk} a bien été envoyée.")
            return redirect("applications:student_list")
    else:
        form = ApplicationForm()
        # Si l'étudiant arrive depuis un bouton "Postuler" d'un logement, on pré-remplit le Choix 1
        initial_prefs = []
        res_id = request.GET.get("residence")
        unit_type = request.GET.get("type")
        if res_id and unit_type:
            initial_prefs.append({
                "rank": 1,
                "residence": res_id,
                "preferred_unit_type": unit_type,
            })
        formset = ApplicationPreferenceFormSet(initial=initial_prefs)

    return render(
        request,
        "applications/create_application.html",
        {"form": form, "formset": formset},
    )


@login_required
def student_notifications_view(request):
    """Affiche les notifications de l'étudiant et les marque comme lues."""
    if request.user.user_type != User.UserType.STUDENT:
        return redirect("accounts:agent_dashboard")

    notifications = request.user.notifications.all()
    # On crée une copie de la liste avant de marquer comme lues pour l'affichage
    notif_list = list(notifications)
    notifications.filter(is_read=False).update(is_read=True)

    return render(
        request,
        "applications/notifications.html",
        {"notifications": notif_list},
    )