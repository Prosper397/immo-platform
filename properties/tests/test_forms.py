"""
Tests des formulaires de l'application properties — Immo Platform
"""

from decimal import Decimal

from django import forms
from django.test import TestCase

from properties.forms import (
    ContactForm,
    PropertyFilterForm,
    PropertyForm,
    PropertyImageFormSet,
)


class PropertyFormTests(TestCase):
    """Tests de validation du PropertyForm (prix, surface, croisé)."""

    def test_clean_price_accepts_value_in_range(self) -> None:
        form = PropertyForm()
        form.cleaned_data = {"price": Decimal("85000")}
        self.assertEqual(form.clean_price(), Decimal("85000"))

    def test_clean_price_rejects_value_below_minimum(self) -> None:
        form = PropertyForm()
        form.cleaned_data = {"price": Decimal("500")}
        with self.assertRaises(forms.ValidationError):
            form.clean_price()

    def test_clean_price_rejects_value_above_maximum(self) -> None:
        form = PropertyForm()
        form.cleaned_data = {"price": Decimal("2_000_000_000_000")}
        with self.assertRaises(forms.ValidationError):
            form.clean_price()

    def test_clean_surface_accepts_value_in_range(self) -> None:
        form = PropertyForm()
        form.cleaned_data = {"surface": 78}
        self.assertEqual(form.clean_surface(), 78)

    def test_clean_surface_rejects_value_out_of_range(self) -> None:
        form = PropertyForm()
        form.cleaned_data = {"surface": 2}
        with self.assertRaises(forms.ValidationError):
            form.clean_surface()

    def test_clean_cross_field_vente_requires_min_price(self) -> None:
        form = PropertyForm()
        form.cleaned_data = {"transaction_type": "vente", "price": Decimal("500000")}
        form.clean()
        self.assertIn("price", form.errors)


class PropertyImageFormSetTests(TestCase):
    """Tests du formset inline d'images (configuration max 6)."""

    def test_formset_limits_images_to_six(self) -> None:
        self.assertEqual(PropertyImageFormSet.max_num, 6)

    def test_formset_validates_max(self) -> None:
        self.assertTrue(PropertyImageFormSet.validate_max)


class ContactFormTests(TestCase):
    """Tests de validation du ContactForm (email)."""

    def errors_for(self, email: str) -> dict:
        """Erreurs du formulaire complet pour une adresse donnée."""
        return ContactForm({"name": "Ama", "email": email, "message": "Bonjour"}).errors

    def test_email_accepts_valid_address(self) -> None:
        self.assertNotIn("email", self.errors_for("jean@example.com"))

    def test_email_accepts_plus_alias(self) -> None:
        self.assertNotIn("email", self.errors_for("jean+immo@gmail.com"))

    def test_email_rejects_invalid_format(self) -> None:
        self.assertIn("email", self.errors_for("not-an-email"))

    def test_email_rejects_disposable_domain(self) -> None:
        self.assertIn("email", self.errors_for("john@Mailinator.com"))


class PropertyFilterFormTests(TestCase):
    """Les paramètres d'URL invalides sont ignorés, les valides conservés."""

    def test_invalid_values_are_ignored(self) -> None:
        form = PropertyFilterForm({"max_price": "abc", "sort": "pirate", "city": "Lomé"})
        self.assertEqual(form.valid_filters(), {"city": "Lomé"})

    def test_empty_values_are_ignored(self) -> None:
        self.assertEqual(PropertyFilterForm({"city": "", "max_price": ""}).valid_filters(), {})

    def test_zero_max_price_is_a_real_filter(self) -> None:
        self.assertEqual(
            PropertyFilterForm({"max_price": "0"}).valid_filters(), {"max_price": Decimal("0")}
        )
