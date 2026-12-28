from django.contrib import admin
from .models import (
    Application,
    ApplicationPreference,
    ApplicationStatusHistory,
    Guarantor,
    Notification,
    Reservation,
)


class ApplicationPreferenceInline(admin.TabularInline):
    """Affiche les vœux classés (choix 1, 2, 3) directement dans la page d'une candidature."""

    model = ApplicationPreference
    extra = 1  # Affiche 1 ligne vide par défaut pour ajouter un vœu rapidement


class ApplicationStatusHistoryInline(admin.TabularInline):
    """Affiche l'historique des changements de statut en lecture seule dans la candidature."""

    model = ApplicationStatusHistory
    extra = 0
    readonly_fields = ("old_status", "new_status", "reason", "changed_by", "changed_at")
    can_delete = False  # On empêche de supprimer l'historique (traçabilité)


@admin.register(Guarantor)
class GuarantorAdmin(admin.ModelAdmin):
    """Permet de consulter et valider les garants."""

    list_display = ("full_name", "requirement", "status", "email", "phone")
    list_filter = ("requirement", "status")
    search_fields = ("full_name", "email")


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    """Interface de gestion des candidatures pour les agents."""

    list_display = (
        "id",
        "student",
        "status",
        "channel",
        "desired_start_date",
        "desired_end_date",
        "dossier_complet",
        "created_at",
    )
    list_filter = ("status", "channel", "created_at")
    search_fields = ("student__user__email", "student__user__first_name", "student__user__last_name")
    inlines = [ApplicationPreferenceInline, ApplicationStatusHistoryInline]

    @admin.display(boolean=True, description="Complet ?")
    def dossier_complet(self, obj):
        """Affiche une icône verte/rouge selon que la méthode is_complete() renvoie True ou False."""
        return obj.is_complete()

    def save_model(self, request, obj, form, change):
        """
        S'exécute automatiquement quand on clique sur 'Enregistrer' dans l'admin.
        - À la création : crée la première ligne d'historique + une notification.
        - À la modification (si le statut change) : ajoute une ligne d'historique + une notification.
        """
        old_status = ""
        if change:
            # Récupère l'ancien statut avant la sauvegarde
            old_status = Application.objects.get(pk=obj.pk).status

        super().save_model(request, obj, form, change)

        # Cas 1 : nouvelle candidature OU Cas 2 : statut modifié
        if not change or old_status != obj.status:
            ApplicationStatusHistory.objects.create(
                application=obj,
                old_status=old_status,
                new_status=obj.status,
                reason=obj.decision_reason,
                changed_by=request.user,
            )
            Notification.objects.create(
                recipient=obj.student.user,
                title=f"Mise à jour de votre candidature #{obj.pk}",
                message=(
                    f"Votre candidature est passée au statut « {obj.get_status_display()} »."
                    + (f" Motif : {obj.decision_reason}" if obj.decision_reason else "")
                ),
            )


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    """Permet de gérer les réservations et propositions de logements."""

    list_display = ("id", "student", "unit", "start_date", "end_date", "status")
    list_filter = ("status", "unit__residence")
    search_fields = ("student__user__email", "unit__code")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Permet de vérifier les notifications envoyées aux étudiants."""

    list_display = ("title", "recipient", "is_read", "created_at")
    list_filter = ("is_read", "created_at")
    search_fields = ("recipient__email", "title")