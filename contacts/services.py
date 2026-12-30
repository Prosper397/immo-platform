"""
Services — écritures de la messagerie.

La création d'une demande appartient à ``properties.services`` : elle part
d'une fiche annonce. Ici, on gère la demande une fois reçue.
"""

from properties.models import Contact


def set_read_state(contact: Contact, *, is_read: bool) -> None:
    """Marque une demande comme lue ou non lue, sans écriture inutile."""
    if contact.is_read == is_read:
        return
    contact.is_read = is_read
    contact.save(update_fields=["is_read"])
