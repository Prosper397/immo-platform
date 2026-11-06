"""
Tests des formulaires de l'application properties — Immo Platform
"""

from decimal import Decimal

from django import forms
from django.test import TestCase

from properties.forms import ContactForm, PropertyForm, PropertyImageFormSet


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

    def test_clean_email_accepts_valid_address(self) -> None:
        form = ContactForm()
        form.cleaned_data = {"email": "jean@example.com"}
        self.assertEqual(form.clean_email(), "jean@example.com")

    def test_clean_email_rejects_invalid_format(self) -> None:
        form = ContactForm()
        form.cleaned_data = {"email": "not-an-email"}
        with self.assertRaises(forms.ValidationError):
            form.clean_email()

    def test_clean_email_rejects_disposable_domain(self) -> None:
        form = ContactForm()
        form.cleaned_data = {"email": "john@mailinator.com"}
        with self.assertRaises(forms.ValidationError):
            form.clean_email()
