from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from accounts.models import AgentProfile, StudentProfile
from residences.models import Residence, Unit


class Guarantor(models.Model):
    """Représente le garant financier d'un étudiant pour sa candidature."""

    # Indique si le garant est exigé ou non selon le profil/durée
    class Requirement(models.TextChoices):
        REQUIRED = "REQUIRED", "Obligatoire"
        OPTIONAL = "OPTIONAL", "Facultatif"
        NOT_REQUIRED = "NOT_REQUIRED", "Non requis"

    # Statut de vérification du garant par un agent
    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "En attente"
        APPROVED = "APPROVED", "Validé"
        REJECTED = "REJECTED", "Refusé"

    requirement = models.CharField(
        "Exigence du garant",
        max_length=15,
        choices=Requirement.choices,
        default=Requirement.REQUIRED,
    )
    full_name = models.CharField("Nom complet du garant", max_length=150, blank=True)
    email = models.EmailField("Email du garant", blank=True)
    phone = models.CharField("Téléphone du garant", max_length=25, blank=True)
    relationship = models.CharField("Lien (ex: Parent)", max_length=60, blank=True)
    status = models.CharField(
        "Statut de vérification",
        max_length=15,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    verification_note = models.TextField("Remarque de vérification", blank=True)

    class Meta:
        verbose_name = "Garant"
        verbose_name_plural = "Garants"

    def __str__(self):
        # Si aucun nom n'est saisi (ex: non requis), on affiche juste le statut
        return self.full_name or f"Garant ({self.get_requirement_display()})"


class Application(models.Model):
    """Le dossier de candidature déposé par un étudiant (ou saisi par un agent)."""

    # Tous les états possibles d'une candidature
    class Status(models.TextChoices):
        TO_COMPLETE = "TO_COMPLETE", "À compléter"
        UNDER_REVIEW = "UNDER_REVIEW", "En étude"
        ACCEPTED = "ACCEPTED", "Acceptée"
        REJECTED = "REJECTED", "Refusée"
        WAITLIST = "WAITLIST", "Liste d'attente"
        WITHDRAWN = "WITHDRAWN", "Retirée"

    # Par quel canal la candidature est arrivée
    class Channel(models.TextChoices):
        WEB = "WEB", "Site web"
        EMAIL = "EMAIL", "Email"
        PHONE = "PHONE", "Téléphone"
        IN_PERSON = "IN_PERSON", "Présentiel"

    # Étudiant concerné par la candidature
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="applications",
        verbose_name="Étudiant",
    )
    # Garant lié (peut être vide tant que non renseigné ou non requis)
    guarantor = models.OneToOneField(
        Guarantor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="application",
        verbose_name="Garant",
    )
    channel = models.CharField(
        "Canal de dépôt",
        max_length=15,
        choices=Channel.choices,
        default=Channel.WEB,
    )
    # Si un agent saisit la candidature pour un étudiant, on garde sa trace
    created_by_agent = models.ForeignKey(
        AgentProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="submitted_applications",
        verbose_name="Saisie par l'agent",
    )
    status = models.CharField(
        "Statut",
        max_length=20,
        choices=Status.choices,
        default=Status.TO_COMPLETE,
    )
    desired_start_date = models.DateField("Date d'entrée souhaitée")
    desired_end_date = models.DateField("Date de sortie souhaitée")
    student_notes = models.TextField("Commentaires de l'étudiant", blank=True)
    decision_reason = models.TextField("Motif de la dernière décision", blank=True)
    created_at = models.DateTimeField("Date de création", auto_now_add=True)
    updated_at = models.DateTimeField("Dernière mise à jour", auto_now=True)

    class Meta:
        verbose_name = "Candidature"
        verbose_name_plural = "Candidatures"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Candidature #{self.pk} - {self.student.user.email} ({self.get_status_display()})"

    def clean(self):
        """Empêche d'enregistrer une date de fin avant la date de début."""
        if self.desired_start_date and self.desired_end_date:
            if self.desired_end_date <= self.desired_start_date:
                raise ValidationError("La date de sortie doit être après la date d'entrée.")

    def is_complete(self) -> bool:
        """
        Vérifie si le dossier est complet :
        - contact d'urgence renseigné
        - au moins 1 vœu de résidence
        - au moins 1 justificatif déposé
        - garant validé/renseigné si obligatoire
        """
        has_contact = self.student.has_emergency_contact()
        has_preferences = self.preferences.exists()
        has_docs = self.student.documents.exists()
        guarantor_ok = True
        if self.guarantor and self.guarantor.requirement == Guarantor.Requirement.REQUIRED:
            guarantor_ok = bool(self.guarantor.full_name and self.guarantor.email)
        return has_contact and has_preferences and has_docs and guarantor_ok


class ApplicationPreference(models.Model):
    """Un choix classé par ordre de préférence (vœu 1, vœu 2...) dans une candidature."""

    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="preferences",
        verbose_name="Candidature",
    )
    residence = models.ForeignKey(
        Residence,
        on_delete=models.CASCADE,
        verbose_name="Résidence souhaitée",
    )
    # Réutilise les 4 types de logements définis dans Unit.UnitType
    preferred_unit_type = models.CharField(
        "Type de logement souhaité",
        max_length=20,
        choices=Unit.UnitType.choices,
        default=Unit.UnitType.SINGLE,
    )
    # Ordre de préférence : 1 = premier choix, 2 = deuxième choix, etc.
    rank = models.PositiveSmallIntegerField("Priorité (1 = 1er choix)")

    class Meta:
        verbose_name = "Vœu de logement"
        verbose_name_plural = "Vœux de logement"
        ordering = ["rank"]
        # Empêche d'avoir deux fois le rang 1 dans la même candidature
        unique_together = ("application", "rank")

    def __str__(self):
        return f"Choix {self.rank} : {self.residence.name} ({self.get_preferred_unit_type_display()})"


class ApplicationStatusHistory(models.Model):
    """Conserve l'historique de chaque changement de statut d'une candidature."""

    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="status_history",
        verbose_name="Candidature",
    )
    old_status = models.CharField("Ancien statut", max_length=20, choices=Application.Status.choices, blank=True)
    new_status = models.CharField("Nouveau statut", max_length=20, choices=Application.Status.choices)
    reason = models.TextField("Motif du changement", blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Modifié par",
    )
    changed_at = models.DateTimeField("Date du changement", auto_now_add=True)

    class Meta:
        verbose_name = "Historique de statut"
        verbose_name_plural = "Historiques de statuts"
        ordering = ["-changed_at"]

    def __str__(self):
        return f"Candidature #{self.application_id} : {self.old_status} → {self.new_status}"


class Reservation(models.Model):
    """Réservation ferme d'un logement précis pour un étudiant sur une période."""

    class Status(models.TextChoices):
        PROPOSED = "PROPOSED", "Proposée"
        CONFIRMED = "CONFIRMED", "Confirmée"
        CANCELLED = "CANCELLED", "Annulée"

    application = models.OneToOneField(
        Application,
        on_delete=models.CASCADE,
        related_name="reservation",
        verbose_name="Candidature",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="reservations",
        verbose_name="Étudiant",
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="reservations",
        verbose_name="Logement attribué",
    )
    start_date = models.DateField("Date de début")
    end_date = models.DateField("Date de fin")
    status = models.CharField(
        "Statut de la réservation",
        max_length=15,
        choices=Status.choices,
        default=Status.PROPOSED,
    )
    created_at = models.DateTimeField("Date de création", auto_now_add=True)

    class Meta:
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Réservation #{self.pk} - {self.unit.code} ({self.get_status_display()})"

    def clean(self):
        """
        Règles métier avant sauvegarde :
        1. Date de fin > date de début.
        2. Pas de réservations actives qui se chevauchent pour le même étudiant.
        """
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValidationError("La date de fin doit être après la date de début.")

        if self.status != self.Status.CANCELLED and self.student_id and self.start_date and self.end_date:
            # Cherche une autre réservation active du même étudiant dont les dates se croisent
            overlapping = Reservation.objects.filter(
                student=self.student,
                status__in=[self.Status.PROPOSED, self.Status.CONFIRMED],
                start_date__lt=self.end_date,
                end_date__gt=self.start_date,
            ).exclude(pk=self.pk)

            if overlapping.exists():
                raise ValidationError(
                    "Cet étudiant a déjà une réservation active sur cette période (chevauchement interdit)."
                )


class Notification(models.Model):
    """Message affiché à l'utilisateur lorsqu'un statut change."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="Destinataire",
    )
    title = models.CharField("Titre", max_length=150)
    message = models.TextField("Message")
    is_read = models.BooleanField("Lue", default=False)
    created_at = models.DateTimeField("Créée le", auto_now_add=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} → {self.recipient.email}"