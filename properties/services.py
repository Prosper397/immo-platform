"""
Services métier — Immo Platform

Logique métier réutilisable, hors de la couche vue.
"""

from django.conf import settings
from django.core.mail import send_mail

from properties.models import Contact, Property


def create_property_with_images(user, form, formset) -> Property:
    """
    Crée une annonce (propriétaire = user) puis enregistre ses images.

    Args:
        user: User — propriétaire de l'annonce.
        form: PropertyForm — formulaire validé.
        formset: PropertyImageFormSet — formset inline validé des images.

    Returns:
        Property — l'annonce créée.
    """
    property_: Property = form.save(commit=False)
    property_.owner = user
    property_.save()
    formset.instance = property_
    formset.save()
    return property_


def update_property_with_images(form, formset) -> Property:
    """
    Enregistre les modifications d'une annonce et de ses images.

    Args:
        form: PropertyForm — formulaire validé, lié à l'annonce.
        formset: PropertyImageFormSet — ajouts, changements et suppressions.

    Returns:
        Property — l'annonce mise à jour.
    """
    property_: Property = form.save()
    formset.save()
    return property_


def create_contact_request(property_: Property, form) -> Contact:
    """
    Enregistre une demande de contact pour une annonce donnée.

    Args:
        property_: Property — annonce concernée.
        form: ContactForm — formulaire validé.

    Returns:
        Contact — la demande de contact créée.
    """
    contact: Contact = form.save(commit=False)
    contact.property = property_
    contact.save()
    return contact


def send_contact_email(contact: Contact) -> None:
    """
    Envoie l'email de notification au propriétaire (prop de l'annonce).

    Args:
        contact: Contact — demande de contact enrichie (property renseigné).
    """
    property_: Property = contact.property
    send_mail(
        subject=f"[Immo Platform] Nouveau message pour « {property_.title} »",
        message=(
            f"De : {contact.name} <{contact.email}>\n"
            f"Téléphone : {contact.phone or '—'}\n\n"
            f"{contact.message}"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[property_.owner.email] if property_.owner.email else [],
        fail_silently=True,
    )
