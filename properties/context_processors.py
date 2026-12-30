"""
Context processors — variables globales des templates.
"""

from django.http import HttpRequest

from properties.selectors import unread_contacts_count


def unread_messages(request: HttpRequest) -> dict[str, int]:
    """Nombre de demandes non lues, pour le badge de la navigation."""
    if not request.user.is_authenticated:
        return {"unread_messages_count": 0}
    return {"unread_messages_count": unread_contacts_count(request.user)}
