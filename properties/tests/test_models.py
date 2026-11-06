"""
Tests unitaires du modèle Property et de ses relations.
"""

from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.test import TestCase, TransactionTestCase

from properties.models import Contact, Favorite, Property, PropertyImage


class PropertyModelTests(TestCase):
    """Tests du modèle Property."""

    def setUp(self) -> None:
        self.owner = User.objects.create_user(
            username="owner_m", password="s3curePass!23", email="owner_m@example.com"
        )
        self.property = Property.objects.create(
            owner=self.owner,
            title="Superbe appartement à Lomé",
            description="Un appartement lumineux.",
            transaction_type="vente",
            property_type="appartement",
            price=Decimal("85000"),
            surface=78,
            rooms=3,
            bedrooms=2,
            bathrooms=2,
            address="12 Rue des Fleurs",
            city="Lomé",
            is_published=True,
        )

    def test_property_str(self) -> None:
        self.assertEqual(
            str(self.property),
            "Superbe appartement à Lomé - Lomé (Vente)",
        )

    def test_property_get_absolute_url(self) -> None:
        self.assertEqual(self.property.get_absolute_url(), f"/annonces/{self.property.pk}/")

    def test_property_main_image_without_images(self) -> None:
        self.assertIsNone(self.property.main_image)

    def test_property_main_image_returns_main_image_url(self) -> None:
        from django.core.files.uploadedfile import SimpleUploadedFile

        image = PropertyImage.objects.create(
            property=self.property,
            image=SimpleUploadedFile("test.jpg", b"file", content_type="image/jpeg"),
            is_main=True,
        )
        self.assertEqual(self.property.main_image, image.image.url)


class FavoriteModelTests(TransactionTestCase):
    """Tests du modèle Favori (unicité user + property)."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(username="user_fav", password="s3curePass!23")
        self.property = Property.objects.create(
            owner=self.user,
            title="Annonce favori",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=Decimal("1000"),
            surface=25,
            address="1 Rue A",
            city="Lomé",
            is_published=True,
        )

    def test_favorite_unique_together(self) -> None:
        Favorite.objects.create(user=self.user, property=self.property)
        with self.assertRaises(IntegrityError):
            Favorite.objects.create(user=self.user, property=self.property)


class ContactModelTests(TestCase):
    """Tests du modèle Contact."""

    def setUp(self) -> None:
        self.owner = User.objects.create_user(
            username="owner_c", password="s3curePass!23", email="owner_c@example.com"
        )
        self.property = Property.objects.create(
            owner=self.owner,
            title="Annonce contact",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=Decimal("1000"),
            surface=25,
            address="1 Rue A",
            city="Lomé",
            is_published=True,
        )
        self.contact = Contact.objects.create(
            property=self.property,
            name="Jean",
            email="jean@example.com",
            message="Bonjour",
        )

    def test_contact_str(self) -> None:
        self.assertEqual(str(self.contact), "Jean - Annonce contact")
