from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("inscription/", views.register_view, name="register"),
    path("connexion/", views.login_view, name="login"),
    path("deconnexion/", views.logout_view, name="logout"),
    path("espace-etudiant/", views.student_dashboard, name="student_dashboard"),
    path("espace-agent/", views.agent_dashboard, name="agent_dashboard"),
    path("espace-etudiant/profil/", views.student_profile_view, name="student_profile"),
    path("espace-etudiant/justificatifs/", views.student_documents_view, name="student_documents"),
    path("espace-agent/justificatifs/", views.agent_documents_view, name="agent_documents"),
    path("espace-agent/justificatifs/<int:pk>/verifier/", views.agent_document_review_view, name="agent_document_review"),
]