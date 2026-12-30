"""
Sélecteurs — lectures de l'application properties.

Convention du projet : un sélecteur lit et n'écrit jamais ; un service écrit.
Les sélecteurs assemblent les briques du ``PropertyQuerySet`` et préchargent les
relations affichées, pour que ni les vues ni les templates ne causent de N+1.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from django.contrib.auth.models import AnonymousUser, User
from django.db.models import Count, Q, QuerySet

from properties.managers import PropertyQuerySet
from properties.models import Contact, Favorite, Property

# La clé primaire départage les égalités : sans elle, deux annonces au même prix
# pourraient changer de page d'une requête à l'autre.
SORT_ORDERS: dict[str, tuple[str, ...]] = {
    "newest": ("-created_at", "-pk"),
    "price_asc": ("price", "-pk"),
    "price_desc": ("-price", "-pk"),
}


@dataclass(frozen=True, slots=True)
class OwnerStats:
    """Compteurs du tableau de bord d'un propriétaire."""

    total: int
    published: int
    drafts: int
    unread_messages: int


def latest_properties() -> PropertyQuerySet:
    """Annonces publiées, les plus récentes d'abord (page d'accueil)."""
    return Property.objects.published().with_images().order_by(*SORT_ORDERS["newest"])


def search_properties(filters: Mapping[str, object]) -> PropertyQuerySet:
    """
    Annonces publiées correspondant aux critères.

    Args:
        filters: critères déjà validés par ``PropertyFilterForm.valid_filters``.
    """
    queryset = Property.objects.published().with_owner_and_images()
    if "city" in filters:
        queryset = queryset.by_city(filters["city"])
    if "transaction_type" in filters:
        queryset = queryset.by_transaction(filters["transaction_type"])
    if "property_type" in filters:
        queryset = queryset.by_property_type(filters["property_type"])
    if "max_price" in filters:
        queryset = queryset.by_max_price(filters["max_price"])
    if "q" in filters:
        queryset = queryset.search(filters["q"])
    return queryset.order_by(*SORT_ORDERS[filters.get("sort", "newest")])


def visible_properties(user: User | AnonymousUser) -> PropertyQuerySet:
    """Annonces consultables par ``user``, avec propriétaire et photos."""
    return Property.objects.visible_to(user).with_owner_and_images()


def owner_properties(owner: User) -> PropertyQuerySet:
    """Toutes les annonces d'un propriétaire, brouillons compris."""
    return Property.objects.by_owner(owner).with_images().order_by(*SORT_ORDERS["newest"])


def owner_stats(owner: User) -> OwnerStats:
    """Compteurs du propriétaire, en deux requêtes quel que soit le volume."""
    counts = Property.objects.by_owner(owner).aggregate(
        total=Count("pk"), published=Count("pk", filter=Q(is_published=True))
    )
    return OwnerStats(
        total=counts["total"],
        published=counts["published"],
        drafts=counts["total"] - counts["published"],
        unread_messages=unread_contacts_count(owner),
    )


def unread_contacts_count(owner: User) -> int:
    """Nombre de demandes non lues reçues par un propriétaire."""
    return Contact.objects.filter(property__owner=owner, is_read=False).count()


def visible_favorites(user: User) -> QuerySet[Favorite]:
    """
    Favoris de l'utilisateur encore consultables.

    Une annonce dépubliée disparaît de la liste sans que le favori soit perdu.
    """
    return (
        Favorite.objects.filter(user=user, property__in=Property.objects.visible_to(user))
        .select_related("property__owner")
        .prefetch_related("property__images")
        .order_by("-created_at", "-pk")
    )


def is_favorite(user: User | AnonymousUser, property_: Property) -> bool:
    """Indique si l'annonce fait partie des favoris de l'utilisateur."""
    return user.is_authenticated and Favorite.objects.filter(user=user, property=property_).exists()
