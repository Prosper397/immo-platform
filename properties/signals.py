"""
Signaux — cohérence entre la base et les fichiers.

Seul usage des signaux dans le projet : supprimer une annonce efface ses photos
en cascade sans appeler leur ``delete()``, mais ``post_delete`` est bien émis.
"""

from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from properties.models import PropertyImage


@receiver(post_delete, sender=PropertyImage)
def delete_image_file(sender: type[PropertyImage], instance: PropertyImage, **kwargs) -> None:
    """Supprime le fichier une fois la suppression validée en base."""
    image = instance.image
    if image:
        transaction.on_commit(lambda: image.storage.delete(image.name))
