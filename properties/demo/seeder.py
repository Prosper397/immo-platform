"""
Écriture des données de démonstration.

Une annonce est créée une seule fois, avec ses photos, favoris et demandes. Une
relance ignore ce qui existe déjà : les modifications faites à la main sont
conservées et rien n'est supprimé.
"""

import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from properties.demo.catalog import ACCOUNTS, DEMO_EMAIL_DOMAIN, Account, Listing, build_listings
from properties.demo.pictures import draw_picture
from properties.images import normalize_property_image, validate_property_image
from properties.models import Contact, Favorite, Property, PropertyImage


class DemoAccountConflict(Exception):
    """Un identifiant de démonstration appartient déjà à un vrai compte."""


@dataclass
class SeedReport:
    """Bilan d'une exécution : uniquement ce qui vient d'être créé."""

    accounts: int = 0
    listings: int = 0
    pictures: int = 0
    favorites: int = 0
    requests: int = 0
    total_listings: int = 0
    # Exclu de repr() : un rapport journalisé ne révèle pas le mot de passe.
    generated_password: str | None = field(default=None, repr=False)


def seed_demo_data(count: int, password: str | None = None) -> SeedReport:
    """
    Complète les données de démonstration jusqu'à ``count`` annonces.

    Args:
        count: nombre total d'annonces du catalogue à garantir.
        password: mot de passe à donner à tous les comptes démo. S'il est
            absent, un mot de passe est généré pour les seuls nouveaux comptes.

    Raises:
        DemoAccountConflict: avant toute écriture, si un identifiant est pris.
    """
    _refuse_account_conflicts()
    report = SeedReport()
    # Une base sait annuler ses écritures, pas un disque. Seuls les fichiers
    # écrits par cette exécution sont listés, donc seuls eux sont supprimables.
    written: list[str] = []
    try:
        with transaction.atomic():
            users = _ensure_accounts(password, report)
            _create_missing_listings(count, users, report, written)
    except BaseException:  # Ctrl+C compris.
        storage = PropertyImage._meta.get_field("image").storage
        for name in written:
            storage.delete(name)
        raise
    return report


def _refuse_account_conflicts() -> None:
    """Vérifie que chaque identifiant déjà présent est bien un compte démo."""
    expected = {account.username: account.email for account in ACCOUNTS}
    taken = [
        user.username
        for user in User.objects.filter(username__in=expected).order_by("username")
        if user.email.lower() != expected[user.username]
    ]
    if taken:
        raise DemoAccountConflict(
            f"Identifiant déjà utilisé par un compte hors démonstration : {', '.join(taken)}. "
            "Aucune donnée n'a été écrite. Renommez ce compte, puis relancez la commande "
            f"(les comptes démo ont un email en @{DEMO_EMAIL_DOMAIN})."
        )


def _ensure_accounts(password: str | None, report: SeedReport) -> dict[Account, User]:
    """Crée les comptes manquants ; ne change un mot de passe que s'il est fourni."""
    existing = User.objects.in_bulk([a.username for a in ACCOUNTS], field_name="username")
    users: dict[Account, User] = {}
    for account in ACCOUNTS:
        user = existing.get(account.username)
        if user is None:
            if password is None and report.generated_password is None:
                report.generated_password = secrets.token_urlsafe(12)
            user = User.objects.create_user(
                username=account.username,
                email=account.email,
                password=password or report.generated_password,
                first_name=account.first_name,
                last_name=account.last_name,
            )
            report.accounts += 1
        elif password is not None:
            user.set_password(password)
            user.save(update_fields=["password"])
        users[account] = user
    return users


def _create_missing_listings(
    count: int, users: dict[Account, User], report: SeedReport, written: list[str]
) -> None:
    """Crée les annonces du catalogue absentes de la base."""
    demo_listings = Property.objects.filter(owner__in=users.values())
    known = set(demo_listings.values_list("owner_id", "title"))
    now = timezone.now()
    for listing in build_listings(count):
        if (users[listing.owner].pk, listing.fields["title"]) not in known:
            _create_listing(listing, users, now, report, written)
    report.total_listings = demo_listings.count()


def _create_listing(
    listing: Listing,
    users: dict[Account, User],
    now: datetime,
    report: SeedReport,
    written: list[str],
) -> None:
    """Crée une annonce avec ses photos, ses favoris et ses demandes."""
    property_ = Property.objects.create(owner=users[listing.owner], **listing.fields)
    # auto_now_add ignore la valeur passée à create() : on antidate par update().
    published_at = now - timedelta(days=listing.age_days)
    Property.objects.filter(pk=property_.pk).update(
        created_at=published_at, updated_at=published_at
    )
    report.listings += 1

    for position, scene in enumerate(listing.scenes):
        _add_picture(property_, scene, listing.index, position, written)
        report.pictures += 1

    Favorite.objects.bulk_create(
        Favorite(user=users[fan], property=property_) for fan in listing.fans
    )
    report.favorites += len(listing.fans)

    # Création directe, sans submit_contact_request : aucun email ne doit partir.
    for request in listing.requests:
        contact = Contact.objects.create(
            property=property_,
            name=request.sender.full_name,
            email=request.sender.email,
            phone=request.sender.phone,
            message=request.message,
            is_read=request.is_read,
        )
        Contact.objects.filter(pk=contact.pk).update(
            created_at=now - timedelta(days=request.age_days)
        )
        report.requests += 1


def _add_picture(
    property_: Property, scene: str, listing: int, position: int, written: list[str]
) -> None:
    """Dessine une photo et lui applique le même traitement qu'à un envoi réel."""
    source = draw_picture(scene, listing, position)
    validate_property_image(source)
    photo = PropertyImage(property=property_, is_main=position == 0)
    normalized = normalize_property_image(source)
    photo.image.save(normalized.name, normalized, save=False)
    written.append(photo.image.name)
    photo.save()
