"""
Visibilité des brouillons : fiche, favoris et redirections.
"""

from django.test import TestCase
from django.urls import reverse

from properties.models import Favorite, Property
from tests.factories import create_property, create_user, property_payload


class DraftVisibilityTests(TestCase):
    """Un brouillon n'existe que pour son propriétaire."""

    def setUp(self) -> None:
        self.owner = create_user("proprietaire")
        self.visitor = create_user("visiteur")
        self.draft = create_property(self.owner, title="Brouillon secret", is_published=False)
        self.toggle_url = reverse("properties:favorite_toggle", args=[self.draft.pk])

    def test_owner_can_open_own_draft(self) -> None:
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.draft.get_absolute_url()), "Brouillon secret")

    def test_draft_is_hidden_from_anonymous_and_other_users(self) -> None:
        self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 404)
        self.client.force_login(self.visitor)
        self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 404)

    def test_creating_a_draft_redirects_to_a_working_page(self) -> None:
        self.client.force_login(self.owner)
        payload = property_payload()
        del payload["is_published"]
        response = self.client.post(reverse("properties:create"), payload, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Brouillon enregistré")
        self.assertFalse(Property.objects.get(title="Nouvelle annonce").is_published)

    def test_visitor_cannot_favorite_a_draft(self) -> None:
        self.client.force_login(self.visitor)
        self.assertEqual(self.client.post(self.toggle_url).status_code, 404)
        self.assertFalse(Favorite.objects.exists())

    def test_unpublished_property_disappears_from_favorites(self) -> None:
        Favorite.objects.create(user=self.visitor, property=self.draft)
        self.client.force_login(self.visitor)
        response = self.client.get(reverse("properties:favorites"))
        self.assertNotContains(response, "Brouillon secret")


class FavoriteInterfaceTests(TestCase):
    """Bouton favori de la fiche et redirection après l'action."""

    def setUp(self) -> None:
        self.user = create_user("visiteur")
        self.property = create_property(create_user("proprietaire"))
        self.toggle_url = reverse("properties:favorite_toggle", args=[self.property.pk])

    def test_detail_button_reflects_state(self) -> None:
        self.client.force_login(self.user)
        url = self.property.get_absolute_url()
        self.assertContains(self.client.get(url), "Ajouter aux favoris")
        self.client.post(self.toggle_url)
        self.assertContains(self.client.get(url), "Retirer des favoris")

    def test_redirects_to_local_next_url(self) -> None:
        self.client.force_login(self.user)
        favorites = reverse("properties:favorites")
        self.assertRedirects(self.client.post(self.toggle_url, {"next": favorites}), favorites)

    def test_ignores_external_next_url(self) -> None:
        self.client.force_login(self.user)
        response = self.client.post(self.toggle_url, {"next": "https://pirate.example/"})
        self.assertRedirects(response, self.property.get_absolute_url())
