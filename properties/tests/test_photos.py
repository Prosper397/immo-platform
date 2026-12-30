"""
Gestion des photos lors de la modification d'une annonce.
"""

from django.test import TestCase
from django.urls import reverse

from tests.factories import create_property, create_user, image_upload, property_payload


class PhotoEditionTests(TestCase):
    """POST /annonces/<pk>/modifier/ avec le formset photo."""

    def setUp(self) -> None:
        self.owner = create_user("proprietaire")
        self.property = create_property(self.owner)
        self.url = reverse("properties:update", args=[self.property.pk])
        self.client.force_login(self.owner)

    def add_photo(self) -> None:
        """Ajoute une première photo par le formulaire."""
        payload = property_payload(photos=1, **{"images-0-image": image_upload()})
        self.assertRedirects(self.client.post(self.url, payload), self.property.get_absolute_url())

    def test_owner_can_add_photo_after_creation(self) -> None:
        self.add_photo()
        self.assertEqual(self.property.images.count(), 1)

    def test_owner_can_delete_photo(self) -> None:
        self.add_photo()
        photo = self.property.images.get()
        payload = property_payload(
            photos=1,
            initial=1,
            **{
                "images-0-id": photo.pk,
                "images-0-property": self.property.pk,
                "images-0-DELETE": "on",
            },
        )
        self.assertEqual(self.client.post(self.url, payload).status_code, 302)
        self.assertFalse(self.property.images.exists())

    def test_invalid_file_is_reported_and_nothing_is_saved(self) -> None:
        fake = image_upload()
        fake.file.seek(0)
        fake.file.truncate()
        fake.file.write(b"pas une image")
        fake.file.seek(0)
        payload = property_payload(photos=1, title="Titre modifié", **{"images-0-image": fake})
        response = self.client.post(self.url, payload)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["image_formset"].errors[0])
        self.property.refresh_from_db()
        self.assertEqual(self.property.title, "Appartement témoin")

    def test_non_owner_cannot_post(self) -> None:
        self.client.force_login(create_user("intrus"))
        response = self.client.post(self.url, property_payload(title="Piratée"))
        self.assertEqual(response.status_code, 403)
        self.property.refresh_from_db()
        self.assertEqual(self.property.title, "Appartement témoin")
