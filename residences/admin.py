from django.contrib import admin
from .models import Residence, Unit, University


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    """Gestion simple de la liste des universités."""

    list_display = ("name", "city")
    search_fields = ("name",)


@admin.register(Residence)
class ResidenceAdmin(admin.ModelAdmin):
    """Gestion simple des résidences (bâtiments)."""

    list_display = ("name", "borough", "is_active")
    list_filter = ("is_active", "borough")
    search_fields = ("name", "borough")


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    """Gestion simple des logements (chambres / studios)."""

    list_display = ("code", "residence", "unit_type", "monthly_rent", "is_available")
    list_filter = ("unit_type", "is_available", "residence")
    search_fields = ("code", "residence__name")