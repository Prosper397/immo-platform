"""
Formulaires — Immo Platform

- PropertyForm : création/modification d'annonce avec validation métier.
- PropertyImageFormSet : upload multiple d'images (max 6).
- PropertyFilterForm : filtres, recherche et tri de la liste publique.
- ContactForm : demande de contact avec validation email.
"""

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
        labels = {
            "title": "Titre de l'annonce",
            "description": "Description",
            "transaction_type": "Transaction",
            "property_type": "Type de bien",
            "price": "Prix (FCFA)",
            "surface": "Surface (m²)",
            "rooms": "Pièces",
            "bedrooms": "Chambres",
            "bathrooms": "Salles de bain",
            "address": "Adresse",
            "city": "Ville",
            "is_published": "Publier l'annonce",
        }
        help_texts = {"surface": ""}
        widgets = {
            "description": forms.Textarea(attrs={"rows": 6}),
        }

    def __init__(self, *args: object, **kwargs: object) -> None:
        """Affiche un prix entier : le franc CFA n'a pas de centimes en usage."""
        super().__init__(*args, **kwargs)
        price = self.initial.get("price")
        if price is not None and price == int(price):
            self.initial["price"] = int(price)

    def clean_price(self) -> Decimal:
        """
        Le prix doit être compris entre 1 000 et 9 999 999 999 FCFA.

        Le maximum est celui que la colonne peut stocker (max_digits=12).
        """
        price: Decimal = self.cleaned_data.get("price") or Decimal("0")
        if price < Decimal("1000") or price > Decimal("9999999999"):
            raise forms.ValidationError(
                "Le prix doit être compris entre 1 000 et 9 999 999 999 FCFA."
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


class PropertyFilterForm(forms.Form):
    """
    Filtres de la liste publique, lus depuis la query string.

    Un paramètre d'URL est une entrée non fiable : une valeur invalide est
    absente de ``cleaned_data``, donc ignorée au lieu de provoquer une erreur.
    """

    SORT_CHOICES = [
        ("newest", "Plus récentes"),
        ("price_asc", "Prix croissant"),
        ("price_desc", "Prix décroissant"),
    ]

    q = forms.CharField(required=False, max_length=100, label="Rechercher")
    city = forms.CharField(required=False, max_length=100, label="Ville")
    transaction_type = forms.ChoiceField(
        required=False,
        choices=[("", "Toutes"), *Property.TRANSACTION_CHOICES],
        label="Transaction",
    )
    property_type = forms.ChoiceField(
        required=False,
        choices=[("", "Tous"), *Property.TYPE_CHOICES],
        label="Type de bien",
    )
    max_price = forms.DecimalField(
        required=False, min_value=0, max_digits=12, decimal_places=2, label="Prix max. (FCFA)"
    )
    sort = forms.ChoiceField(required=False, choices=SORT_CHOICES, label="Tri")

    def valid_filters(self) -> dict[str, object]:
        """Retourne uniquement les critères renseignés et valides."""
        self.is_valid()
        return {name: value for name, value in self.cleaned_data.items() if value not in ("", None)}

    def active_filters(self) -> list[dict[str, object]]:
        """
        Critères actifs à afficher, hors tri.

        ``removal`` alimente la balise ``querystring`` : le lien retire ce
        critère et revient à la première page.
        """
        filters = []
        for name, value in self.valid_filters().items():
            if name == "sort":
                continue
            field = self.fields[name]
            if isinstance(field, forms.ChoiceField):
                value = dict(field.choices)[value]
            elif isinstance(value, Decimal):
                value = f"{value:,.0f}".replace(",", "\u202f")
            filters.append(
                {"label": field.label, "value": value, "removal": {name: None, "page": None}}
            )
        return filters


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
            # FileInput simple : l'aperçu et la suppression sont dans le template.
            "image": forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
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
    # Rien à supprimer sur un emplacement encore vide.
    can_delete_extra=False,
)


class ContactForm(forms.ModelForm):
    """
    Demande de contact envoyée depuis la fiche d'une annonce.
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
        labels = {"name": "Nom complet", "email": "Email", "phone": "Téléphone"}
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone": forms.TextInput(
                attrs={"type": "tel", "autocomplete": "tel", "placeholder": "+228 90 00 00 00"}
            ),
            "message": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Bonjour, ce bien m'intéresse…"}
            ),
        }

    def clean_phone(self) -> str:
        """
        Numéro facultatif : chiffres et séparateurs usuels, 8 chiffres minimum.
        """
        phone: str = self.cleaned_data["phone"]
        digits = sum(character.isdigit() for character in phone)
        if phone and (digits < 8 or not set(phone) <= set("0123456789 +().-")):
            raise forms.ValidationError("Veuillez saisir un numéro de téléphone valide.")
        return phone

    def clean_email(self) -> str:
        """
        Rejette les domaines jetables.

        Le format est déjà validé par ``EmailField``.
        """
        email: str = self.cleaned_data["email"]
        domain = email.rsplit("@", 1)[1].lower()
        if domain in self.DISPOSABLE_EMAIL_DOMAINS:
            raise forms.ValidationError("Les adresses email jetables ne sont pas acceptées.")
        return email
