from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from accounts.models import AgentProfile, Role, StudentProfile, User
from .models import Residence, Unit


class HousingDisplayAndRoleTests(TestCase):
    def setUp(self):
        self.residence = Residence.objects.create(
            name="Bloomsbury House",
            borough="Camden",
            is_active=True,
        )
        self.other_residence = Residence.objects.create(
            name="Shoreditch Loft",
            borough="Hackney",
            is_active=True,
        )
        self.unit_single = Unit.objects.create(
            residence=self.residence,
            code="101A",
            unit_type=Unit.UnitType.SINGLE,
            monthly_rent=Decimal("1200.00"),
            is_available=True,
        )
        self.unit_studio = Unit.objects.create(
            residence=self.other_residence,
            code="202S",
            unit_type=Unit.UnitType.STUDIO,
            monthly_rent=Decimal("1650.00"),
            is_available=True,
        )
        self.unit_unavailable = Unit.objects.create(
            residence=self.residence,
            code="999X",
            unit_type=Unit.UnitType.ENSUITE,
            monthly_rent=Decimal("1400.00"),
            is_available=False,
        )

        self.student_user = User.objects.create_user(
            email="student@example.com",
            password="Password123!",
            first_name="Amira",
            last_name="Benali",
            user_type=User.UserType.STUDENT,
        )
        StudentProfile.objects.create(user=self.student_user)

        self.agent_user = User.objects.create_user(
            email="agent@example.com",
            password="Password123!",
            first_name="Marc",
            last_name="Dupont",
            user_type=User.UserType.AGENT,
        )
        self.agent_profile = AgentProfile.objects.create(
            user=self.agent_user,
            employee_id="EMP001",
        )
        admission_role = Role.objects.create(
            code=Role.Code.ADMISSION,
            name="Admission",
        )
        self.agent_profile.roles.add(admission_role)

    def test_home_anonymous_shows_examples_and_requires_login_to_apply(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Exemples de nos logements")
        self.assertContains(response, "Voir plus")
        self.assertContains(response, "Se connecter pour postuler")
        self.assertNotContains(response, f'href="{reverse("applications:create")}"')

    def test_home_student_sees_apply_button(self):
        self.client.force_login(self.student_user)
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'href="{reverse("applications:create")}?residence={self.residence.id}&type=SINGLE"')
        self.assertContains(response, "Déposer une candidature")

    def test_home_agent_never_sees_apply_button(self):
        self.client.force_login(self.agent_user)
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Postuler")
        self.assertNotContains(response, "Déposer une candidature")
        self.assertNotContains(response, "Se connecter pour postuler")

    def test_unit_list_student_sees_all_available_units_and_filters_without_stray_char(self):
        self.client.force_login(self.student_user)
        response = self.client.get(reverse("residences:unit_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "residences/unit_list_student.html")
        self.assertContains(response, "Bloomsbury House")
        self.assertContains(response, "Shoreditch Loft")
        self.assertNotContains(response, "999X")
        self.assertContains(response, "Postuler")
        self.assertNotIn(b"s\n", response.content[-10:])

        filtered = self.client.get(reverse("residences:unit_list"), {"unit_type": Unit.UnitType.STUDIO})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(list(filtered.context["units"]), [self.unit_studio])
        self.assertContains(filtered, "#202S")
        self.assertNotContains(filtered, "#101A")

    def test_unit_list_agent_uses_agent_layout_and_hides_apply(self):
        self.client.force_login(self.agent_user)
        response = self.client.get(reverse("residences:unit_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "residences/unit_list_agent.html")
        self.assertContains(response, "Espace agent")
        self.assertContains(response, "Justificatifs étudiants")
        self.assertNotContains(response, "Postuler")
        self.assertNotContains(response, "Se connecter pour postuler")

    def test_unit_list_anonymous_requires_login_to_apply(self):
        response = self.client.get(reverse("residences:unit_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "residences/unit_list.html")
        self.assertContains(response, "Se connecter pour postuler")
        self.assertNotContains(response, f'href="{reverse("applications:create")}?residence=')

    def test_unit_detail_agent_uses_agent_template_without_apply(self):
        self.client.force_login(self.agent_user)
        response = self.client.get(reverse("residences:unit_detail", args=[self.unit_single.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "residences/unit_detail_agent.html")
        self.assertContains(response, "Espace agent")
        self.assertContains(response, "Mode consultation")
        self.assertNotContains(response, "Postuler pour ce logement")
        self.assertNotContains(response, "Espace étudiant")

    def test_unit_detail_student_and_anonymous(self):
        anon = self.client.get(reverse("residences:unit_detail", args=[self.unit_single.pk]))
        self.assertEqual(anon.status_code, 200)
        self.assertTemplateUsed(anon, "residences/unit_detail.html")
        self.assertContains(anon, "Se connecter pour postuler")

        self.client.force_login(self.student_user)
        student = self.client.get(reverse("residences:unit_detail", args=[self.unit_single.pk]))
        self.assertEqual(student.status_code, 200)
        self.assertTemplateUsed(student, "residences/unit_detail_student.html")
        self.assertContains(student, "Postuler pour ce logement")

    def test_login_respects_next_for_student_and_blocks_apply_next_for_agent(self):
        next_target = f"{reverse('applications:create')}?residence={self.residence.id}&type=SINGLE"
        res_student = self.client.post(
            reverse("accounts:login"),
            {
                "email": "student@example.com",
                "password": "Password123!",
                "next": next_target,
            },
        )
        self.assertRedirects(res_student, next_target)

        self.client.logout()
        res_agent = self.client.post(
            reverse("accounts:login"),
            {
                "email": "agent@example.com",
                "password": "Password123!",
                "next": next_target,
            },
        )
        self.assertRedirects(res_agent, reverse("accounts:agent_dashboard"))
