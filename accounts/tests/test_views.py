"""
Tests des vues de l'application accounts — Immo Platform
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from properties.models import Property


class RegisterViewTests(TestCase):
    """POST /compte/inscription/ — création de compte."""

    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "nouvel_utilisateur",
                "email": "nouvel@example.com",
                "password1": "s3curePass!23",
                "password2": "s3curePass!23",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username="nouvel_utilisateur").exists())
        # Connecte automatiquement après inscription
        self.assertTrue(self.client.session.get("_auth_user_id") is not None)

    def test_register_passwords_mismatch(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "nouvel_utilisateur",
                "email": "nouvel@example.com",
                "password1": "s3curePass!23",
                "password2": "DifferentPass!23",
            },
        )
        self.assertEqual(response.status_code, 200)  # re-render formulaire
        self.assertFalse(User.objects.filter(username="nouvel_utilisateur").exists())

    def test_register_duplicate_email(self):
        User.objects.create_user(
            username="existant", email="existant@example.com", password="s3curePass!23"
        )
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "nouvel_utilisateur",
                "email": "existant@example.com",
                "password1": "s3curePass!23",
                "password2": "s3curePass!23",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="nouvel_utilisateur").exists())


class CustomLoginViewTests(TestCase):
    """POST /compte/connexion/ — connexion."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="utilisateur_test",
            email="utilisateur_test@example.com",
            password="s3curePass!23",
        )

    def test_login_success(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "utilisateur_test", "password": "s3curePass!23"},
        )
        self.assertEqual(response.status_code, 302)

    def test_login_invalid_credentials(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "utilisateur_test", "password": "mauvaisPass!23"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["user"].is_authenticated)


class ProfileViewTests(TestCase):
    """GET /compte/profil/ — profil propriétaire."""

    def test_profile_requires_authentication(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login")))

    def test_profile_authenticated_owner(self):
        user = User.objects.create_user(username="proprio_test", password="s3curePass!23")
        Property.objects.create(
            owner=user,
            title="Annonce proprio",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=1000,
            surface=25,
            address="1 Rue A",
            city="Lomé",
            is_published=True,
        )
        self.client.force_login(user)
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Annonce proprio")


class DashboardViewTests(TestCase):
    """GET /compte/dashboard/ — tableau de bord propriétaire."""

    def test_dashboard_requires_authentication(self):
        response = self.client.get(reverse("accounts:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login")))

    def test_dashboard_returns_200_for_owner(self):
        user = User.objects.create_user(username="proprio_dash", password="s3curePass!23")
        Property.objects.create(
            owner=user,
            title="Annonce dashboard",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=1000,
            surface=25,
            address="1 Rue A",
            city="Lomé",
            is_published=True,
        )
        self.client.force_login(user)
        response = self.client.get(reverse("accounts:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("properties", response.context)
        self.assertEqual(response.context["published_count"], 1)
        self.assertEqual(response.context["draft_count"], 0)
        self.assertEqual(response.context["unread_messages_count"], 0)
