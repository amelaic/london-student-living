from django import forms
from django.forms import inlineformset_factory
from .models import Application, ApplicationPreference


class ApplicationForm(forms.ModelForm):
    """Formulaire principal de dépôt de candidature par l'étudiant."""

    class Meta:
        model = Application
        # L'étudiant ne choisit que ses dates et ses commentaires (pas le statut !)
        fields = ["desired_start_date", "desired_end_date", "student_notes"]
        widgets = {
            "desired_start_date": forms.DateInput(attrs={"type": "date"}),
            "desired_end_date": forms.DateInput(attrs={"type": "date"}),
            "student_notes": forms.Textarea(attrs={"rows": 3}),
        }


# Un formset permet d'afficher plusieurs formulaires de vœux (choix 1, 2, 3) en même temps
ApplicationPreferenceFormSet = inlineformset_factory(
    Application,            # Modèle parent
    ApplicationPreference,  # Modèle enfant
    fields=["rank", "residence", "preferred_unit_type"],
    extra=3,                # Affiche 3 lignes de vœux par défaut
    can_delete=False,
)