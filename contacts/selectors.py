"""
Sélecteurs — lectures de la messagerie.
"""

from dataclasses import dataclass

from django.contrib.auth.models import User
from django.db.models import Count, Q, QuerySet

from properties.models import Contact


@dataclass(frozen=True, slots=True)
class InboxCounts:
    """Compteurs affichés sur les onglets de la messagerie."""

    total: int
    unread: int
    read: int


def inbox(owner: User, state: str = "", query: str = "") -> QuerySet[Contact]:
    """
    Demandes reçues par un propriétaire, les plus récentes d'abord.

    Args:
        owner: propriétaire des annonces concernées.
        state: ``"unread"``, ``"read"`` ou vide pour tout afficher.
        query: texte cherché dans le nom, l'email, le message et l'annonce.
    """
    queryset = Contact.objects.filter(property__owner=owner).select_related("property")
    if state in ("unread", "read"):
        queryset = queryset.filter(is_read=state == "read")
    if query:
        queryset = queryset.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(message__icontains=query)
            | Q(property__title__icontains=query)
        )
    return queryset.order_by("-created_at", "-pk")


def inbox_counts(owner: User) -> InboxCounts:
    """Compteurs de la messagerie, en une seule requête."""
    counts = Contact.objects.filter(property__owner=owner).aggregate(
        total=Count("pk"), unread=Count("pk", filter=Q(is_read=False))
    )
    return InboxCounts(
        total=counts["total"],
        unread=counts["unread"],
        read=counts["total"] - counts["unread"],
    )


def contacts_with_property() -> QuerySet[Contact]:
    """Demandes avec leur annonce, pour contrôler le propriétaire sans N+1."""
    return Contact.objects.select_related("property")
