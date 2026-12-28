from django.contrib import admin

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import AgentProfile, Role, StudentDocument, StudentProfile, User


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    extra = 0


class AgentProfileInline(admin.StackedInline):
    model = AgentProfile
    can_delete = False
    extra = 0
    filter_horizontal = ("roles",)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("email",)
    list_display = ("email", "first_name", "last_name", "user_type", "is_staff", "is_active")
    list_filter = ("user_type", "is_staff", "is_active")
    search_fields = ("email", "first_name", "last_name")

    fieldsets = (
        ("Identifiants", {"fields": ("email", "password")}),
        ("Informations personnelles", {"fields": ("first_name", "last_name", "phone", "user_type")}),
        (
            "Permissions Django",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Dates importantes", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "first_name",
                    "last_name",
                    "user_type",
                    "password1",
                    "password2",
                    "is_staff",
                    "is_active",
                ),
            },
        ),
    )

    def get_inline_instances(self, request, obj=None):
        if obj is None:
            return []
        if obj.is_student:
            return [StudentProfileInline(self.model, self.admin_site)]
        if obj.is_agent:
            return [AgentProfileInline(self.model, self.admin_site)]
        return []


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "description")
    search_fields = ("name", "code")


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "university", "student_id_number", "created_at")
    search_fields = ("user__email", "user__first_name", "user__last_name", "university")


@admin.register(AgentProfile)
class AgentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "employee_id", "department", "get_roles")
    search_fields = ("user__email", "employee_id", "department")
    filter_horizontal = ("roles",)

    @admin.display(description="Rôles")
    def get_roles(self, obj):
        return ", ".join(role.name for role in obj.roles.all()) or "Aucun"

@admin.register(StudentDocument)
class StudentDocumentAdmin(admin.ModelAdmin):
    """Permet de consulter, filtrer et valider les justificatifs étudiants."""

    list_display = ("student", "doc_type", "status", "uploaded_at")
    list_filter = ("doc_type", "status")
    search_fields = ("student__user__email", "student__user__first_name", "student__user__last_name")