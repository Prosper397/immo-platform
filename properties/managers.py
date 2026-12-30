"""
Gestionnaires de querysets — Immo Platform

Exposes des méthodes métier sur les annonces (Property).
"""

from decimal import Decimal

from django.contrib.auth.models import AnonymousUser, User
from django.db import models
from django.db.models import Q


class PropertyQuerySet(models.QuerySet):
    """QuerySet personnalisé pour les annonces immobilières."""

    def published(self) -> "PropertyQuerySet":
        """Annonces publiées uniquement."""
        return self.filter(is_published=True)

    def visible_to(self, user: User | AnonymousUser) -> "PropertyQuerySet":
        """
        Annonces consultables par un utilisateur.

        Un brouillon n'existe que pour son propriétaire : cette règle unique est
        partagée par la fiche, les favoris et le contact.
        """
        if not user.is_authenticated:
            return self.published()
        return self.filter(Q(is_published=True) | Q(owner=user))

    def by_city(self, city: str) -> "PropertyQuerySet":
        """Annonces dont la ville correspond (recherche partielle)."""
        return self.filter(city__icontains=city)

    def by_transaction(self, transaction_type: str) -> "PropertyQuerySet":
        """Annonces filtrées par type de transaction."""
        return self.filter(transaction_type=transaction_type)

    def by_property_type(self, property_type: str) -> "PropertyQuerySet":
        """Annonces filtrées par type de bien."""
        return self.filter(property_type=property_type)

    def by_max_price(self, max_price: Decimal | int) -> "PropertyQuerySet":
        """Annonces dont le prix est inférieur ou égal à max_price."""
        return self.filter(price__lte=max_price)

    def by_owner(self, owner) -> "PropertyQuerySet":
        """Annonces appartenant à un utilisateur donné."""
        return self.filter(owner=owner)

    def search(self, query: str) -> "PropertyQuerySet":
        """Recherche plein texte simple (titre, description, ville)."""
        return self.filter(
            Q(title__icontains=query) | Q(description__icontains=query) | Q(city__icontains=query)
        )

    def with_owner(self) -> "PropertyQuerySet":
        """Eagerly charge le propriétaire (évite le N+1)."""
        return self.select_related("owner")

    def with_images(self) -> "PropertyQuerySet":
        """Eagerly charge les images (évite le N+1)."""
        return self.prefetch_related("images")

    def with_owner_and_images(self) -> "PropertyQuerySet":
        """Propriétaire + images en une seule requête."""
        return self.select_related("owner").prefetch_related("images")
