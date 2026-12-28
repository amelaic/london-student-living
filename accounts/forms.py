from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from .models import StudentProfile, User
from .models import StudentDocument, StudentProfile


class StudentRegistrationForm(UserCreationForm):
    first_name = forms.CharField(
        label="Prénom",
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "Ex. Amira"}),
    )
    last_name = forms.CharField(
        label="Nom",
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "Ex. Benali"}),
    )
    email = forms.EmailField(
        label="Adresse email",
        widget=forms.EmailInput(attrs={"placeholder": "nom@exemple.com"}),
    )
    phone = forms.CharField(
        label="Téléphone",
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "+44 7..."}),
    )
    university = forms.CharField(
        label="Université / École à Londres",
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ex. UCL, King's College..."}),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Un compte existe déjà avec cette adresse email.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].lower()
        user.user_type = User.UserType.STUDENT
        user.phone = self.cleaned_data.get("phone", "")
        if commit:
            user.save()
            StudentProfile.objects.create(
                user=user,
                university=self.cleaned_data.get("university", ""),
            )
        return user


class EmailLoginForm(forms.Form):
    email = forms.EmailField(
        label="Adresse email",
        widget=forms.EmailInput(attrs={"placeholder": "nom@exemple.com", "autofocus": True}),
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={"placeholder": "••••••••"}),
    )

    def __init__(self, *args, **kwargs):
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")

        if email and password:
            self.user_cache = authenticate(username=email.lower(), password=password)
            if self.user_cache is None:
                raise forms.ValidationError("Adresse email ou mot de passe incorrect.")
            if not self.user_cache.is_active:
                raise forms.ValidationError("Ce compte est désactivé.")
        return cleaned_data

    def get_user(self):
        return self.user_cache


class StudentProfileForm(forms.ModelForm):
    """Formulaire permettant à l'étudiant de compléter son profil et son contact d'urgence."""

    class Meta:
        model = StudentProfile
        # Champs que l'étudiant a le droit de modifier lui-même
        fields = [
            "university_ref",
            "university",
            "student_id_number",
            "date_of_birth",
            "nationality",
            "emergency_contact_name",
            "emergency_contact_phone",
            "emergency_contact_relation",
        ]
        # Permet d'afficher un sélecteur de calendrier natif pour la date de naissance
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
        }


class StudentDocumentForm(forms.ModelForm):
    """Formulaire permettant à l'étudiant d'envoyer un justificatif (PDF ou image)."""

    class Meta:
        model = StudentDocument
        # L'étudiant choisit uniquement le type et le fichier (pas le statut de validation !)
        fields = ["doc_type", "file"]