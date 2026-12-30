"""
Liste publique : robustesse des paramètres d'URL et pagination.
"""

from django.test import TestCase
from django.urls import reverse

from tests.factories import create_property, create_user


class ListParametersTests(TestCase):
    """GET /annonces/ avec des paramètres variés."""

    @classmethod
    def setUpTestData(cls) -> None:
        owner = create_user("proprietaire")
        for index in range(10):
            create_property(owner, title=f"Bien {index}", price=10_000 * (index + 1))

    def test_invalid_max_price_does_not_crash(self) -> None:
        response = self.client.get(reverse("properties:list"), {"max_price": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["paginator"].count, 10)

    def test_max_price_and_sort_are_applied(self) -> None:
        response = self.client.get(
            reverse("properties:list"), {"max_price": "30000", "sort": "price_desc"}
        )
        titles = [property_.title for property_ in response.context["properties"]]
        self.assertEqual(titles, ["Bien 2", "Bien 1", "Bien 0"])

    def test_pagination_keeps_filters_and_sort(self) -> None:
        response = self.client.get(
            reverse("properties:list"), {"property_type": "appartement", "sort": "price_asc"}
        )
        self.assertContains(
            response, 'href="?property_type=appartement&amp;sort=price_asc&amp;page=2"'
        )
