"""
Tests des vues de l'application properties — Immo Platform
"""

import base64
import shutil
import tempfile
from decimal import Decimal

from django.contrib.auth.models import AnonymousUser, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from properties.context_processors import unread_messages
from properties.models import Contact, Favorite, Property

TEST_MEDIA_ROOT = tempfile.mkdtemp()


def create_property(owner, **overrides):
    """
    Factory simple pour créer une annonce.
    """
    data = {
        "title": "Superbe appartement à Lomé",
        "description": "Un appartement lumineux et confortable.",
        "transaction_type": "vente",
        "property_type": "appartement",
        "price": Decimal("85000"),
        "surface": 78,
        "rooms": 3,
        "bedrooms": 2,
        "bathrooms": 2,
        "address": "12 Rue des Fleurs",
        "city": "Lomé",
        "is_published": True,
    }
    data.update(overrides)
    return Property.objects.create(owner=owner, **data)


class HomeViewTests(TestCase):
    """GET / — page d'accueil : annonces publiées."""

    def test_home_page_returns_200(self) -> None:
        response = self.client.get(reverse("properties:home"))
        self.assertEqual(response.status_code, 200)

    def test_home_only_lists_published_properties(self) -> None:
        owner = User.objects.create_user(username="owner1", password="s3curePass!23")
        create_property(owner, title="Annonce Publiee")
        create_property(owner, title="Brouillon", is_published=False)

        response = self.client.get(reverse("properties:home"))
        self.assertContains(response, "Annonce Publiee")
        self.assertNotContains(response, "Brouillon")


class PropertyListViewTests(TestCase):
    """GET /annonces/ — liste avec filtres, recherche et tri."""

    def test_list_returns_200(self) -> None:
        response = self.client.get(reverse("properties:list"))
        self.assertEqual(response.status_code, 200)

    def test_list_filters_by_city(self) -> None:
        owner = User.objects.create_user(username="owner2", password="s3curePass!23")
        create_property(owner, title="Annonce Lomé", city="Lomé")
        create_property(owner, title="Annonce Cotonou", city="Cotonou")

        response = self.client.get(reverse("properties:list"), {"city": "Lomé"})
        self.assertContains(response, "Annonce Lomé")
        self.assertNotContains(response, "Annonce Cotonou")


class PropertyDetailViewTests(TestCase):
    """GET/POST /annonces/<pk>/ — détail + formulaire de contact."""

    def setUp(self) -> None:
        self.owner = User.objects.create_user(username="owner3", password="s3curePass!23")
        self.property = create_property(self.owner)

    def test_detail_returns_200_for_published_property(self) -> None:
        response = self.client.get(self.property.get_absolute_url())
        self.assertEqual(response.status_code, 200)

    def test_detail_returns_404_for_missing_property(self) -> None:
        response = self.client.get(reverse("properties:detail", args=[9999]))
        self.assertEqual(response.status_code, 404)

    def test_contact_form_creates_inquiry(self) -> None:
        response = self.client.post(
            reverse("properties:detail", args=[self.property.pk]),
            {
                "name": "Jean Dupont",
                "email": "jean@example.com",
                "phone": "2290000000",
                "message": "Bonjour, je suis intéressé.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Contact.objects.filter(property=self.property, email="jean@example.com").exists()
        )

    def test_contact_form_invalid_does_not_create_inquiry(self) -> None:
        response = self.client.post(
            reverse("contacts:send", args=[self.property.pk]),
            {"name": "", "email": "not-an-email", "message": ""},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Contact.objects.exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PropertyCreateViewTests(TestCase):
    """GET/POST /annonces/nouvelle/ — création d'annonce (auth requise)."""

    @classmethod
    def tearDownClass(cls) -> None:
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self) -> None:
        self.user = User.objects.create_user(username="createur", password="s3curePass!23")

    def valid_payload(self, **overrides: object) -> dict:
        """
        Données POST valides pour la création d'annonce, formset d'images inclus.
        """
        data = {
            "title": "Nouvelle annonce",
            "description": "Un appartement lumineux et confortable.",
            "transaction_type": "location",
            "property_type": "appartement",
            "price": "75000",
            "surface": "60",
            "rooms": "2",
            "bedrooms": "1",
            "bathrooms": "1",
            "address": "1 Rue du Test",
            "city": "Lomé",
            "is_published": "on",
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "6",
        }
        data.update(overrides)
        return data

    def test_create_requires_authentication(self) -> None:
        response = self.client.get(reverse("properties:create"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login")))

    def test_create_get_returns_200_and_exposes_formset(self) -> None:
        self.client.force_login(self.user)
        response = self.client.get(reverse("properties:create"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("image_formset", response.context)

    def test_create_post_with_empty_formset_creates_property(self) -> None:
        self.client.force_login(self.user)
        response = self.client.post(reverse("properties:create"), self.valid_payload())
        self.assertEqual(response.status_code, 302)
        property_ = Property.objects.get(title="Nouvelle annonce")
        self.assertEqual(property_.owner, self.user)

    def test_create_post_saves_uploaded_image(self) -> None:
        self.client.force_login(self.user)
        image = SimpleUploadedFile(
            "photo.gif",
            base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"),
            content_type="image/gif",
        )
        payload = self.valid_payload(
            **{
                "images-TOTAL_FORMS": "1",
                "images-0-image": image,
                "images-0-is_main": "on",
            }
        )
        response = self.client.post(reverse("properties:create"), payload)
        self.assertEqual(response.status_code, 302)
        property_ = Property.objects.get(title="Nouvelle annonce")
        self.assertEqual(property_.images.count(), 1)
        self.assertTrue(property_.images.first().is_main)


class PropertyUpdateViewTests(TestCase):
    """GET/PUT /annonces/<pk>/modifier/ — modification (propriétaire seul)."""

    def setUp(self) -> None:
        self.owner = User.objects.create_user(username="owner_maj", password="s3curePass!23")
        self.property = create_property(self.owner)

    def test_update_requires_authentication(self) -> None:
        response = self.client.get(reverse("properties:update", args=[self.property.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login")))

    def test_update_forbidden_for_non_owner(self) -> None:
        stranger = User.objects.create_user(username="stranger_maj", password="s3curePass!23")
        self.client.force_login(stranger)
        response = self.client.get(reverse("properties:update", args=[self.property.pk]))
        self.assertEqual(response.status_code, 403)

    def test_owner_can_update(self) -> None:
        self.client.force_login(self.owner)
        response = self.client.get(reverse("properties:update", args=[self.property.pk]))
        self.assertEqual(response.status_code, 200)


class PropertyDeleteViewTests(TestCase):
    """DELETE /annonces/<pk>/supprimer/ — suppression (propriétaire seul)."""

    def setUp(self) -> None:
        self.owner = User.objects.create_user(username="owner_del", password="s3curePass!23")
        self.property = create_property(self.owner)

    def test_delete_requires_authentication(self) -> None:
        response = self.client.get(reverse("properties:delete", args=[self.property.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login")))

    def test_delete_forbidden_for_non_owner(self) -> None:
        stranger = User.objects.create_user(username="stranger_del", password="s3curePass!23")
        self.client.force_login(stranger)
        response = self.client.post(reverse("properties:delete", args=[self.property.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Property.objects.filter(pk=self.property.pk).exists())

    def test_owner_can_delete(self) -> None:
        self.client.force_login(self.owner)
        response = self.client.post(reverse("properties:delete", args=[self.property.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Property.objects.filter(pk=self.property.pk).exists())


class PropertyFavoriteToggleViewTests(TestCase):
    """POST /annonces/<pk>/favorir/ — ajout / retrait de favori."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(username="user_fav", password="s3curePass!23")
        self.property = create_property(self.user)

    def test_toggle_creates_favorite(self) -> None:
        self.client.force_login(self.user)
        response = self.client.post(reverse("properties:favorite_toggle", args=[self.property.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Favorite.objects.filter(user=self.user, property=self.property).exists())

    def test_toggle_deletes_favorite_on_second_post(self) -> None:
        Favorite.objects.create(user=self.user, property=self.property)
        self.client.force_login(self.user)
        response = self.client.post(reverse("properties:favorite_toggle", args=[self.property.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Favorite.objects.filter(user=self.user, property=self.property).exists())


class PropertyFavoritesListViewTests(TestCase):
    """GET /annonces/favoris/ — liste des annonces favorisées."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(username="user_fav2", password="s3curePass!23")
        self.property = create_property(self.user, title="Villa favoritee")

    def test_favorites_requires_authentication(self) -> None:
        response = self.client.get(reverse("properties:favorites"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login")))

    def test_favorites_list_returns_200_and_shows_property(self) -> None:
        Favorite.objects.create(user=self.user, property=self.property)
        self.client.force_login(self.user)
        response = self.client.get(reverse("properties:favorites"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Villa favoritee")


class UnreadMessagesContextProcessorTests(TestCase):
    """Context processor `unread_messages` — badge de messages non lus."""

    def setUp(self) -> None:
        self.owner = User.objects.create_user(username="owner4", password="s3curePass!23")
        self.property = create_property(self.owner)
        self.contact = Contact.objects.create(
            property=self.property,
            name="Jean Dupont",
            email="jean@example.com",
            message="Bonjour, je suis intéressé.",
        )

    def test_returns_zero_for_anonymous_user(self) -> None:
        request = RequestFactory().get("/")
        request.user = AnonymousUser()
        self.assertEqual(unread_messages(request)["unread_messages_count"], 0)

    def test_returns_unread_count_for_owner(self) -> None:
        self.client.force_login(self.owner)
        response = self.client.get(reverse("properties:home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["unread_messages_count"], 1)

    def test_returns_zero_when_all_messages_read(self) -> None:
        self.contact.is_read = True
        self.contact.save()
        self.client.force_login(self.owner)
        response = self.client.get(reverse("properties:home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["unread_messages_count"], 0)
