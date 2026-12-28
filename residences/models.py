from django.db import models


class University(models.Model):
    """Liste des universités de Londres (liée au profil étudiant)."""

    name = models.CharField("Nom de l'université", max_length=150, unique=True)
    city = models.CharField("Ville", max_length=100, default="Londres")

    class Meta:
        verbose_name = "Université"
        verbose_name_plural = "Universités"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Residence(models.Model):
    """Un bâtiment / complexe étudiant géré par London Student Living."""

    name = models.CharField("Nom de la résidence", max_length=150)
    borough = models.CharField("Quartier / Borough", max_length=100, blank=True)
    is_active = models.BooleanField("Active", default=True)

    class Meta:
        verbose_name = "Résidence"
        verbose_name_plural = "Résidences"
        ordering = ["name"]

    def __str__(self):
        # Affiche le nom de la résidence dans l'admin Django
        return self.name


class Unit(models.Model):
    """Un logement précis (chambre ou studio) à l'intérieur d'une résidence."""

    # Les 4 types d'hébergement définis dans le cahier des charges
    class UnitType(models.TextChoices):
        SINGLE = "SINGLE", "Chambre individuelle"
        ENSUITE = "ENSUITE", "Chambre avec salle de bain privative (en-suite)"
        STUDIO = "STUDIO", "Studio indépendant"
        SHARED_FLAT = "SHARED_FLAT", "Chambre en appartement partagé (shared flat)"

    # Lien vers la résidence (si la résidence est supprimée, ses logements le sont aussi)
    residence = models.ForeignKey(
        Residence,
        on_delete=models.CASCADE,
        related_name="units",
        verbose_name="Résidence",
    )
    # Numéro ou code unique du logement dans cette résidence (ex: "104A")
    code = models.CharField("Code logement", max_length=40)
    # Type d'hébergement choisi parmi les 4 options ci-dessus
    unit_type = models.CharField(
        "Type de logement",
        max_length=20,
        choices=UnitType.choices,
        default=UnitType.SINGLE,
    )
    image = models.ImageField(
        upload_to="units/",
        blank=True,
        null=True,
        verbose_name="Photo du logement",
    )
    # Prix mensuel du logement
    monthly_rent = models.DecimalField(
        "Loyer mensuel (£)", max_digits=8, decimal_places=2, default=0
    )
    # Indique si le logement est libre pour une nouvelle réservation
    is_available = models.BooleanField("Disponible", default=True)

    class Meta:
        verbose_name = "Logement"
        verbose_name_plural = "Logements"
        # Empêche d'avoir deux logements avec le même code dans la même résidence
        unique_together = ("residence", "code")

    def __str__(self):
        # Ex: "Bloomsbury House - 104A (Studio indépendant)"
        return f"{self.residence.name} - {self.code} ({self.get_unit_type_display()})"