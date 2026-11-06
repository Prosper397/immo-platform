"""
Tests des méthodes métier du PropertyQuerySet personnalisé.
"""

from decimal import Decimal

from django.contrib.auth.models import User
from django.db.models import QuerySet
from django.test import TestCase

from properties.models import Property


class PropertyQuerySetTests(TestCase):
    """Tests des méthodes du QuerySet métier (manager)."""

    def setUp(self) -> None:
        self.owner = User.objects.create_user(username="owner_q", password="s3curePass!23")
        self.published = Property.objects.create(
            owner=self.owner,
            title="Annonce Publique",
            description="Description",
            transaction_type="vente",
            property_type="appartement",
            price=Decimal("85000"),
            surface=78,
            address="12 Rue des Fleurs",
            city="Lomé",
            is_published=True,
        )
        self.draft = Property.objects.create(
            owner=self.owner,
            title="Annonce Brouillon",
            description="Description",
            transaction_type="vente",
            property_type="appartement",
            price=Decimal("50000"),
            surface=60,
            address="12 Rue des Fleurs",
            city="Lomé",
            is_published=False,
        )

    def test_published_returns_only_published(self) -> None:
        """Seules les annonces publiées sont retournées."""
        self.assertEqual(list(Property.objects.published()), [self.published])

    def test_by_city_returns_matching_properties(self) -> None:
        villa = Property.objects.create(
            owner=self.owner,
            title="Villa à Cotonou",
            description="Description",
            transaction_type="location",
            property_type="villa",
            price=Decimal("200000"),
            surface=300,
            address="1 Rue B",
            city="Cotonou",
            is_published=True,
        )
        self.assertEqual(list(Property.objects.published().by_city("Cotonou")), [villa])
        self.assertEqual(list(Property.objects.published().by_city("Lomé")), [self.published])

    def test_by_max_price_filters(self) -> None:
        cher = Property.objects.create(
            owner=self.owner,
            title="Annonce Chère",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=Decimal("900000"),
            surface=30,
            address="2 Rue C",
            city="Lomé",
            is_published=True,
        )
        self.assertEqual(
            list(Property.objects.published().by_max_price(Decimal("100000"))),
            [self.published],
        )
        self.assertEqual(
            list(Property.objects.published().by_max_price(Decimal("1000000")).filter(pk=cher.pk)),
            [cher],
        )

    def test_by_transaction_filters(self) -> None:
        self.assertEqual(
            list(Property.objects.published().by_transaction("vente")),
            [self.published],
        )
        self.assertEqual(list(Property.objects.published().by_transaction("location")), [])

    def test_with_owner_and_images_is_eager_loaded(self) -> None:
        qs: QuerySet[Property] = Property.objects.with_owner_and_images()
        self.assertIsInstance(qs, QuerySet)
        self.assertIn("owner", qs.query.select_related)
