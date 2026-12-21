from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from .forms import EmailLoginForm, StudentRegistrationForm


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
