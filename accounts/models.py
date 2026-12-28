from django.db import models


from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Manager personnalisé utilisant l'email comme identifiant unique."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("L'adresse email est obligatoire.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("user_type", User.UserType.AGENT)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Un superutilisateur doit avoir is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Un superutilisateur doit avoir is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    class UserType(models.TextChoices):
        STUDENT = "STUDENT", "Étudiant"
        AGENT = "AGENT", "Agent"

    username = None  # Supprimé : on se connecte avec l'email
    email = models.EmailField("Adresse email", unique=True)
    user_type = models.CharField(
        "Type de compte",
        max_length=10,
        choices=UserType.choices,
        default=UserType.STUDENT,
    )
    phone = models.CharField("Téléphone", max_length=20, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.get_full_name() or self.email} ({self.get_user_type_display()})"

    @property
    def is_student(self):
        return self.user_type == self.UserType.STUDENT

    @property
    def is_agent(self):
        return self.user_type == self.UserType.AGENT

    def has_role(self, role_code: str) -> bool:
        """Vérifie si l'agent possède un rôle donné (ex: 'FINANCE')."""
        if self.is_superuser:
            return True
        if not self.is_agent or not hasattr(self, "agent_profile"):
            return False
        return self.agent_profile.roles.filter(code=role_code).exists()


class Role(models.Model):
    class Code(models.TextChoices):
        ADMISSION = "ADMISSION", "Admission (candidatures)"
        FINANCE = "FINANCE", "Finance (factures et paiements)"
        MAINTENANCE = "MAINTENANCE", "Maintenance (demandes et interventions)"
        RECEPTION = "RECEPTION", "Réception (accueil et états des lieux)"
        RESPONSABLE = "RESPONSABLE", "Responsable (gestion des résidences)"
        ADMIN = "ADMIN", "Administrateur"

    code = models.CharField("Code", max_length=20, choices=Code.choices, unique=True)
    name = models.CharField("Nom du rôle", max_length=80)
    description = models.TextField("Description", blank=True)

    class Meta:
        verbose_name = "Rôle"
        verbose_name_plural = "Rôles"
        ordering = ["name"]

    def __str__(self):
        return self.name


class StudentProfile(models.Model):
    """Informations complémentaires propres à un étudiant."""

    # Lien 1-à-1 avec le compte utilisateur (un étudiant = un seul profil)
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile",
        limit_choices_to={"user_type": User.UserType.STUDENT},
    )

    # Lien vers la table University créée dans residences (optionnel au début)
    university_ref = models.ForeignKey(
        "residences.University",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="students",
        verbose_name="Université (liste)",
    )
    # Champ texte libre gardé en secours si l'université n'est pas encore dans la liste
    university = models.CharField("Université / École (texte libre)", max_length=150, blank=True)
    student_id_number = models.CharField("Numéro étudiant", max_length=50, blank=True)
    date_of_birth = models.DateField("Date de naissance", null=True, blank=True)
    nationality = models.CharField("Nationalité", max_length=80, blank=True)

    # --- Contact d'urgence ---
    emergency_contact_name = models.CharField(
        "Nom du contact d'urgence", max_length=120, blank=True
    )
    emergency_contact_phone = models.CharField(
        "Téléphone du contact d'urgence", max_length=25, blank=True
    )
    emergency_contact_relation = models.CharField(
        "Lien avec l'étudiant (ex: Parent)", max_length=60, blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Profil étudiant"
        verbose_name_plural = "Profils étudiants"

    def __str__(self):
        # Affiche le nom complet de l'étudiant, sinon son email
        return f"Étudiant : {self.user.get_full_name() or self.user.email}"

    def has_emergency_contact(self) -> bool:
        """Vérifie si le contact d'urgence est bien renseigné (nom + téléphone)."""
        return bool(self.emergency_contact_name and self.emergency_contact_phone)


class StudentDocument(models.Model):
    """Justificatif déposé par un étudiant (passeport, lettre d'admission, etc.)."""

    # Types de documents acceptés
    class DocumentType(models.TextChoices):
        PASSPORT = "PASSPORT", "Passeport / Pièce d'identité"
        ADMISSION_LETTER = "ADMISSION_LETTER", "Lettre d'admission universitaire"
        VISA = "VISA", "Visa / Share code"
        PROOF_OF_FUNDS = "PROOF_OF_FUNDS", "Justificatif de ressources"
        OTHER = "OTHER", "Autre justificatif"

    # Statut de vérification par un agent
    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "En attente de vérification"
        APPROVED = "APPROVED", "Validé"
        REJECTED = "REJECTED", "Refusé"

    # Étudiant propriétaire du document
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="documents",
        verbose_name="Étudiant",
    )
    doc_type = models.CharField(
        "Type de document",
        max_length=30,
        choices=DocumentType.choices,
    )
    # Fichier enregistré dans le dossier media/student_documents/
    file = models.FileField("Fichier", upload_to="student_documents/%Y/%m/")
    status = models.CharField(
        "Statut",
        max_length=15,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    # Remarque éventuelle de l'agent (ex: "Image floue, merci de renvoyer")
    review_note = models.TextField("Commentaire de vérification", blank=True)
    uploaded_at = models.DateTimeField("Date de dépôt", auto_now_add=True)

    class Meta:
        verbose_name = "Justificatif étudiant"
        verbose_name_plural = "Justificatifs étudiants"
        ordering = ["-uploaded_at"]

    def __str__(self):
        # Ex: "Passeport - Amira Benali (En attente de vérification)"
        return f"{self.get_doc_type_display()} - {self.student.user.email} ({self.get_status_display()})"


class AgentProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="agent_profile",
        limit_choices_to={"user_type": User.UserType.AGENT},
    )
    employee_id = models.CharField("Matricule", max_length=30, unique=True)
    department = models.CharField("Service", max_length=100, blank=True)
    roles = models.ManyToManyField(
        Role,
        related_name="agents",
        verbose_name="Rôles attribués",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Profil agent"
        verbose_name_plural = "Profils agents"

    def __str__(self):
        return f"Agent : {self.user.get_full_name() or self.user.email} ({self.employee_id})"