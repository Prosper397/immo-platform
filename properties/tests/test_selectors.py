"""
Sélecteurs : résultats, compteurs et absence de N+1.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from properties import selectors
from properties.models import Favorite, PropertyImage
from tests.factories import create_contact, create_property, create_user


class SelectorTests(TestCase):
    """Lectures de l'application properties."""

    def setUp(self) -> None:
        self.owner = create_user("proprietaire")

    def test_owner_stats(self) -> None:
        published = create_property(self.owner)
        create_property(self.owner, is_published=False)
        create_contact(published)
        create_contact(published, is_read=True)
        create_contact(create_property(create_user("voisin")))
        self.assertEqual(
            selectors.owner_stats(self.owner),
            selectors.OwnerStats(total=2, published=1, drafts=1, unread_messages=1),
        )

    def test_equal_prices_have_a_stable_order(self) -> None:
        created = [create_property(self.owner).pk for _ in range(5)]
        found = selectors.search_properties({"sort": "price_asc"}).values_list("pk", flat=True)
        self.assertEqual(list(found), created[::-1])


class QueryCountTests(TestCase):
    """Le nombre de requêtes ne dépend pas du nombre d'annonces."""

    def setUp(self) -> None:
        self.user = create_user("proprietaire")
        self.client.force_login(self.user)

    def add_properties(self, count: int) -> None:
        """Ajoute des annonces illustrées, favorites et contactées."""
        for _ in range(count):
            property_ = create_property(self.user)
            for index in range(2):
                PropertyImage.objects.create(property=property_, image=f"fictive-{index}.webp")
            Favorite.objects.create(user=self.user, property=property_)
            create_contact(property_)

    def count_queries(self, url: str) -> int:
        """Nombre de requêtes SQL nécessaires pour afficher une page."""
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(self.client.get(url).status_code, 200)
        return len(queries)

    def test_pages_have_no_n_plus_one(self) -> None:
        names = (
            "properties:home",
            "properties:list",
            "properties:favorites",
            "accounts:dashboard",
            "accounts:profile",
            "contacts:list",
        )
        self.add_properties(1)
        before = {name: self.count_queries(reverse(name)) for name in names}
        self.add_properties(4)
        after = {name: self.count_queries(reverse(name)) for name in names}
        self.assertEqual(before, after)
