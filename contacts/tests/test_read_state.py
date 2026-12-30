"""
État lu / non lu : modification en POST uniquement, par le propriétaire.
"""

from django.test import TestCase
from django.urls import reverse

from tests.factories import create_contact, create_property, create_user


class ReadStateTests(TestCase):
    """POST /contacts/<pk>/lue/ et /non-lue/."""

    def setUp(self) -> None:
        self.owner = create_user("proprietaire")
        self.contact = create_contact(create_property(self.owner))

    def test_get_is_refused_and_changes_nothing(self) -> None:
        self.client.force_login(self.owner)
        for name in ("mark_read", "mark_unread"):
            response = self.client.get(reverse(f"contacts:{name}", args=[self.contact.pk]))
            self.assertEqual(response.status_code, 405)
        self.contact.refresh_from_db()
        self.assertFalse(self.contact.is_read)

    def test_other_user_gets_404(self) -> None:
        self.client.force_login(create_user("intrus"))
        response = self.client.post(reverse("contacts:mark_read", args=[self.contact.pk]))
        self.assertEqual(response.status_code, 404)
        self.contact.refresh_from_db()
        self.assertFalse(self.contact.is_read)

    def test_other_user_cannot_delete(self) -> None:
        self.client.force_login(create_user("intrus"))
        response = self.client.post(reverse("contacts:delete", args=[self.contact.pk]))
        self.assertEqual(response.status_code, 403)
