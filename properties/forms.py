"""
Formulaires — Immo Platform

- PropertyForm : création/modification d'annonce avec validation métier.
- PropertyImageFormSet : upload multiple d'images (max 6).
- ContactForm : demande de contact avec validation email.
"""

import re
from decimal import Decimal

from django import forms

from .models import Contact, Property, PropertyImage


class PropertyForm(forms.ModelForm):
    """
    Formulaire de création / modification d'annonce immobilière.
    """

    class Meta:
        model = Property
        fields = [
            "title",
            "description",
            "transaction_type",
            "property_type",
            "price",
            "surface",
            "rooms",
            "bedrooms",
            "bathrooms",
            "address",
            "city",
            "is_published",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_price(self) -> Decimal:
        """
        Le prix doit être compris entre 1 000 et 10^12 (FCFA).
        """
        price: Decimal = self.cleaned_data.get("price") or Decimal("0")
        if price < Decimal("1000") or price > Decimal("1000000000000"):
            raise forms.ValidationError(
                "Le prix doit être compris entre 1 000 et 10 000 000 000 000 FCFA."
            )
        return price

    def clean_surface(self) -> int:
        """
        La surface doit être comprise entre 5 et 10 000 m².
        """
        surface: int = self.cleaned_data.get("surface") or 0
        if surface < 5 or surface > 10000:
            raise forms.ValidationError("La surface doit être comprise entre 5 et 10 000 m².")
        return surface

    def clean(self) -> dict:
        """
        Validation croisée : une annonce 'vente' doit avoir un prix >= 1 000 000 FCFA.
        """
        cleaned_data = super().clean()
        transaction_type = cleaned_data.get("transaction_type")
        price = cleaned_data.get("price")
        if transaction_type == "vente" and price is not None and price < Decimal("1000000"):
            self.add_error(
                "price", "Pour une annonce en VENTE, le prix minimum est de 1 000 000 FCFA."
            )
        return cleaned_data


class PropertyImageForm(forms.ModelForm):
    """
    Formulaire pour une seule image d'annonce.
    """

    class Meta:
        model = PropertyImage
        fields = ["image", "is_main"]
        labels = {
            "image": "Photo",
            "is_main": "Photo principale",
        }
        widgets = {
            "image": forms.ClearableFileInput(
                attrs={
                    "class": "file-input file-input-bordered w-full",
                    "accept": "image/*",
                }
            ),
            "is_main": forms.CheckboxInput(attrs={"class": "checkbox checkbox-primary"}),
        }


PropertyImageFormSet = forms.inlineformset_factory(
    Property,
    PropertyImage,
    form=PropertyImageForm,
    fk_name="property",
    fields=["image", "is_main"],
    extra=3,
    max_num=6,
    validate_max=True,
    can_delete=True,
)


class ContactForm(forms.ModelForm):
    """
    Formulaire de demande de contact (email + message).
    """

    DISPOSABLE_EMAIL_DOMAINS = (
        "mailinator.com",
        "yopmail.com",
        "tempmail.com",
        "guerrillamail.com",
        "10minutemail.com",
        "throwawaymail.com",
        "trashmail.com",
    )

    class Meta:
        model = Contact
        fields = ["name", "email", "phone", "message"]
        widgets = {
            "message": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_email(self) -> str:
        """
        Valide le format email (regex simple) et rejette les domaines jetables.
        """
        email = self.cleaned_data.get("email")
        if not email:
            return email
        if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email):
            raise forms.ValidationError("Veuillez saisir une adresse email valide.")
        domain = email.split("@")[1].lower()
        if domain in self.DISPOSABLE_EMAIL_DOMAINS:
            raise forms.ValidationError("Les adresses email jetables ne sont pas acceptées.")
        return email
