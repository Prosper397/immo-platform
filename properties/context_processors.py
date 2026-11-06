"""
Context processors — Immo Platform

Fournit les variables de contexte globales aux templates.
"""

from properties.models import Contact


def unread_messages(request):
    """
    Retourne le nombre de demandes de contact non lues
    pour l'utilisateur connecté (propriétaire d'une annonce).
    """
    unread_count = 0
    if request.user.is_authenticated:
        unread_count = Contact.objects.filter(
            property__owner=request.user,
            is_read=False,
        ).count()
    return {"unread_messages_count": unread_count}
