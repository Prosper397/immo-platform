"""
Fabriques de données partagées par les tests.
"""

import io
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from properties.models import Contact, Property

PASSWORD = "s3curePass!23"


def create_user(username: str, **overrides: object) -> User:
    """Crée un utilisateur avec un email dérivé de son nom."""
    data: dict = {"email": f"{username}@example.com", "password": PASSWORD, **overrides}
    return User.objects.create_user(username=username, **data)


def create_property(owner: User, **overrides: object) -> Property:
    """Crée une annonce publiée valide ; chaque champ est surchargeable."""
    data: dict = {
        "title": "Appartement témoin",
        "description": "Un appartement lumineux.",
        "transaction_type": "location",
        "property_type": "appartement",
        "price": Decimal("150000"),
        "surface": 78,
        "address": "12 rue des Fleurs",
        "city": "Lomé",
        "is_published": True,
        **overrides,
    }
    return Property.objects.create(owner=owner, **data)


def create_contact(property_: Property, **overrides: object) -> Contact:
    """Crée une demande de contact non lue."""
    data: dict = {
        "name": "Ama Mensah",
        "email": "ama@example.com",
        "message": "Bonjour, ce bien est-il disponible ?",
        **overrides,
    }
    return Contact.objects.create(property=property_, **data)


def image_upload(
    name: str = "photo.jpg",
    size: tuple[int, int] = (800, 600),
    image_format: str = "JPEG",
    **save_options: object,
) -> SimpleUploadedFile:
    """Génère en mémoire une véritable image prête à être envoyée."""
    buffer = io.BytesIO()
    Image.new("RGB", size, "#0f4c3a").save(buffer, image_format, **save_options)
    return SimpleUploadedFile(name, buffer.getvalue(), f"image/{image_format.lower()}")


def property_payload(photos: int = 0, initial: int = 0, **overrides: object) -> dict:
    """Données POST valides pour le formulaire d'annonce et son formset photo."""
    return {
        "title": "Nouvelle annonce",
        "description": "Un appartement lumineux et confortable.",
        "transaction_type": "location",
        "property_type": "appartement",
        "price": "75000",
        "surface": "60",
        "rooms": "2",
        "bedrooms": "1",
        "bathrooms": "1",
        "address": "1 rue du Test",
        "city": "Lomé",
        "is_published": "on",
        "images-TOTAL_FORMS": str(photos),
        "images-INITIAL_FORMS": str(initial),
        "images-MIN_NUM_FORMS": "0",
        "images-MAX_NUM_FORMS": "6",
        **overrides,
    }
