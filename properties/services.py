"""
Services — écritures et règles métier de l'application properties.

Convention du projet : toute écriture passe par un service. Les vues ne gèrent
que HTTP (formulaire, message, redirection), les lectures sont dans
``selectors.py``.
"""

import logging

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied
from django.core.mail import EmailMessage
from django.db import transaction
from django.forms import BaseInlineFormSet

from properties.forms import ContactForm, PropertyForm
from properties.images import normalize_property_image
from properties.models import Contact, Favorite, Property, PropertyImage

logger = logging.getLogger(__name__)


# ----------------------------------------------------------
# Annonces et photos
# ----------------------------------------------------------
@transaction.atomic
def create_property_with_images(
    owner: User, form: PropertyForm, formset: BaseInlineFormSet
) -> Property:
    """
    Crée une annonce et ses photos : tout est enregistré, ou rien.

    Args:
        owner: propriétaire de l'annonce.
        form: formulaire d'annonce validé.
        formset: formset photo validé.
    """
    property_: Property = form.save(commit=False)
    property_.owner = owner
    property_.save()
    formset.instance = property_
    save_property_images(formset)
    return property_


@transaction.atomic
def update_property_with_images(form: PropertyForm, formset: BaseInlineFormSet) -> Property:
    """
    Enregistre une annonce modifiée et ses photos : tout, ou rien.

    Args:
        form: formulaire validé, lié à l'annonce.
        formset: formset validé (ajouts, remplacements, suppressions).
    """
    property_: Property = form.save()
    save_property_images(formset)
    return property_


@transaction.atomic
def save_property_images(formset: BaseInlineFormSet) -> None:
    """
    Applique un formset photo validé, puis garantit une seule photo principale.

    Une base de données sait annuler ses écritures, pas un disque : en cas
    d'échec, les fichiers déjà écrits sont supprimés explicitement.
    """
    images: list[PropertyImage] = formset.save(commit=False)
    written: list[PropertyImage] = []
    try:
        for image in formset.deleted_objects:
            image.delete()
        for image in images:
            if not image.image._committed:
                _discard_replaced_file(image)
                image.image = normalize_property_image(image.image)
                written.append(image)
            image.save()
        newly_main = [
            form.instance
            for form in formset.forms
            if form.instance in images and "is_main" in form.changed_data and form.instance.is_main
        ]
        _ensure_single_main_image(formset.instance, newly_main[-1] if newly_main else None)
    except Exception:
        for image in written:
            if image.image._committed:
                image.image.storage.delete(image.image.name)
        raise


def _discard_replaced_file(image: PropertyImage) -> None:
    """Supprime l'ancien fichier d'une photo remplacée, une fois la base validée."""
    if image.pk is None:
        return
    previous = PropertyImage.objects.get(pk=image.pk).image
    transaction.on_commit(lambda: previous.storage.delete(previous.name))


def _ensure_single_main_image(property_: Property, preferred: PropertyImage | None) -> None:
    """
    Garde une seule photo principale.

    Priorité à celle que l'utilisateur vient de cocher, puis à l'actuelle, puis
    à la plus ancienne (ordre par défaut du modèle).
    """
    main = preferred or PropertyImage.objects.filter(property=property_).first()
    if main is None:
        return
    siblings = PropertyImage.objects.filter(property=property_)
    siblings.exclude(pk=main.pk).filter(is_main=True).update(is_main=False)
    siblings.filter(pk=main.pk, is_main=False).update(is_main=True)


# ----------------------------------------------------------
# Favoris
# ----------------------------------------------------------
def toggle_favorite(user: User, property_: Property) -> bool:
    """
    Ajoute l'annonce aux favoris, ou l'en retire.

    Returns:
        bool: True si l'annonce est désormais en favori.
    """
    favorite, created = Favorite.objects.get_or_create(user=user, property=property_)
    if not created:
        favorite.delete()
    return created


# ----------------------------------------------------------
# Demandes de contact
# ----------------------------------------------------------
def submit_contact_request(
    property_: Property, form: ContactForm, sender: User | AnonymousUser
) -> Contact:
    """
    Enregistre une demande de contact puis prévient le propriétaire.

    Raises:
        PermissionDenied: si le propriétaire tente de se contacter lui-même.
    """
    if property_.owner_id == sender.pk:
        raise PermissionDenied("Un propriétaire ne peut pas contacter sa propre annonce.")

    contact: Contact = form.save(commit=False)
    contact.property = property_
    contact.save()
    notify_owner(contact)
    return contact


def notify_owner(contact: Contact) -> None:
    """
    Envoie la demande par email au propriétaire de l'annonce.

    Une panne du serveur mail est journalisée sans interrompre le visiteur : sa
    demande est déjà enregistrée et visible dans la messagerie.
    """
    owner = contact.property.owner
    if not owner.email:
        return
    # Un retour à la ligne dans un en-tête d'email est interdit.
    title = " ".join(contact.property.title.split())
    message = EmailMessage(
        subject=f"[Immo Platform] Nouveau message pour « {title} »",
        body=(
            f"De : {contact.name} <{contact.email}>\n"
            f"Téléphone : {contact.phone or '—'}\n\n"
            f"{contact.message}"
        ),
        to=[owner.email],
        reply_to=[contact.email],
    )
    try:
        message.send()
    except OSError:  # SMTPException et erreurs réseau en héritent.
        logger.exception("Notification non envoyée pour la demande de contact %s", contact.pk)
