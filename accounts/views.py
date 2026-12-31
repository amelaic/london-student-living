from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from .forms import EmailLoginForm, StudentRegistrationForm
from .forms import StudentDocumentForm, StudentProfileForm
from .models import StudentDocument, User
from .decorators import agent_required


def _redirect_by_role(user):
    if user.is_superuser or user.is_agent:
        return redirect("accounts:agent_dashboard")
    return redirect("accounts:student_dashboard")


def register_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    if request.method == "POST":
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Votre compte étudiant a été créé avec succès !")
            return redirect("accounts:student_dashboard")
    else:
        form = StudentRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    next_url = request.POST.get("next") or request.GET.get("next", "")

    if request.method == "POST":
        form = EmailLoginForm(request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                if not ((user.is_agent or user.is_superuser) and next_url.startswith("/candidatures/")):
                    return redirect(next_url)
            return _redirect_by_role(user)
    else:
        form = EmailLoginForm()

    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": next_url},
    )


def logout_view(request):
    logout(request)
    messages.info(request, "Vous êtes maintenant déconnecté.")
    return redirect("core:home")


@login_required
def student_dashboard(request):
    if request.user.is_agent and not request.user.is_superuser:
        return redirect("accounts:agent_dashboard")
    return render(request, "accounts/student_dashboard.html")

@login_required
def agent_dashboard(request):
    if request.user.is_student and not request.user.is_superuser:
        return redirect("accounts:student_dashboard")
    roles = []
    if hasattr(request.user, "agent_profile"):
        roles = request.user.agent_profile.roles.all()

    can_review_documents = (
        request.user.is_superuser
        or request.user.has_role("ADMISSION")
        or request.user.has_role("ADMIN")
    )
    return render(
        request,
        "accounts/agent_dashboard.html",
        {
            "roles": roles,
            "can_review_documents": can_review_documents,
        },
    )

@login_required
def student_profile_view(request):
    """Affiche et met à jour le profil de l'étudiant connecté."""
    # Sécurité : si un agent essaie d'ouvrir cette page, on le renvoie vers son espace
    if request.user.user_type != User.UserType.STUDENT:
        return redirect("accounts:agent_dashboard")

    # Récupère le profil lié à l'étudiant connecté
    profile = request.user.student_profile

    if request.method == "POST":
        # On remplit le formulaire avec les nouvelles données envoyées
        form = StudentProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Votre profil a bien été mis à jour.")
            return redirect("accounts:student_profile")
    else:
        # En GET, on affiche le formulaire pré-rempli avec les infos actuelles
        form = StudentProfileForm(instance=profile)

    return render(request, "accounts/student_profile.html", {"form": form, "profile": profile})


@login_required
def student_documents_view(request):
    """Permet à l'étudiant de consulter ses justificatifs et d'en déposer de nouveaux."""
    if request.user.user_type != User.UserType.STUDENT:
        return redirect("accounts:agent_dashboard")

    profile = request.user.student_profile
    documents = profile.documents.all()

    if request.method == "POST":
        # request.FILES est obligatoire pour récupérer le fichier uploadé
        form = StudentDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)  # On attend avant de sauvegarder
            doc.student = profile          # On associe le document à l'étudiant connecté
            doc.save()
            messages.success(request, "Votre justificatif a bien été envoyé.")
            return redirect("accounts:student_documents")
    else:
        form = StudentDocumentForm()

    return render(
        request,
        "accounts/student_documents.html",
        {"form": form, "documents": documents},
    )


@agent_required("ADMISSION")
def agent_documents_view(request):
    """Liste des justificatifs étudiants à vérifier (réservé au rôle ADMISSION / superuser)."""
    status_filter = request.GET.get("status", "PENDING")
    documents = StudentDocument.objects.select_related("student", "student__user")
    if status_filter:
        documents = documents.filter(status=status_filter)

    return render(
        request,
        "accounts/agent_documents.html",
        {
            "documents": documents,
            "status_filter": status_filter,
            "statuses": StudentDocument.VerificationStatus.choices,
            "can_review_documents": True,
        },
    )


@agent_required("ADMISSION")
def agent_document_review_view(request, pk):
    """Valider ou refuser un justificatif avec un commentaire optionnel."""
    doc = get_object_or_404(StudentDocument.objects.select_related("student__user"), pk=pk)

    if request.method == "POST":
        action = request.POST.get("action")
        note = request.POST.get("review_note", "").strip()

        if action == "approve":
            doc.status = StudentDocument.VerificationStatus.APPROVED
            doc.review_note = note
            doc.save()
            messages.success(request, "Justificatif validé.")
        elif action == "reject":
            doc.status = StudentDocument.VerificationStatus.REJECTED
            doc.review_note = note
            doc.save()
            messages.warning(request, "Justificatif refusé.")

    return redirect("accounts:agent_documents")