"""
Modification du profil.
"""

from django.test import TestCase
from django.urls import reverse

from tests.factories import create_user


class ProfileUpdateViewTests(TestCase):
    """GET/POST /compte/profil/modifier/."""

    def setUp(self) -> None:
        self.user = create_user("ama")
        self.url = reverse("accounts:profile_edit")
        self.client.force_login(self.user)

    def test_page_displays_the_form(self) -> None:
        response = self.client.get(self.url)
        for name in ("first_name", "last_name", "email"):
            self.assertContains(response, f'name="{name}"')

    def test_user_can_update_profile(self) -> None:
        response = self.client.post(
            self.url, {"first_name": "Ama", "last_name": "Mensah", "email": "ama@nouveau.tg"}
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.get_full_name(), "Ama Mensah")
        self.assertEqual(self.user.email, "ama@nouveau.tg")

    def test_email_of_another_account_is_refused(self) -> None:
        create_user("kofi")
        response = self.client.post(self.url, {"email": "KOFI@example.com"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
