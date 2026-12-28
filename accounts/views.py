from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from .forms import EmailLoginForm, StudentRegistrationForm
from .forms import StudentDocumentForm, StudentProfileForm
from .models import StudentDocument, User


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

    if request.method == "POST":
        form = EmailLoginForm(request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return _redirect_by_role(user)
    else:
        form = EmailLoginForm()

    return render(request, "accounts/login.html", {"form": form})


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
    return render(request, "accounts/agent_dashboard.html", {"roles": roles})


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