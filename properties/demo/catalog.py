"""
Catalogue de démonstration : quelles données, sans aucune écriture.

Le catalogue est déterministe : l'annonce n° 7 est identique à chaque appel, et
demander 30 annonces au lieu de 24 prolonge la liste sans changer le début.
C'est ce qui rend la commande ``seed_demo`` relançable sans doublon.

Les prix sont des ordres de grandeur choisis pour la démonstration.
"""

import random
from collections import Counter
from dataclasses import dataclass

# « .example » est réservé (RFC 2606) : aucun email ne peut partir vers un tiers.
DEMO_EMAIL_DOMAIN = "immo-demo.example"

MAX_AGE_DAYS = 60
MAX_FAVORITES_PER_ACCOUNT = 8
MAX_REQUESTS_PER_LISTING = 4


@dataclass(frozen=True)
class Account:
    """Compte de démonstration."""

    first_name: str
    last_name: str
    phone: str = ""

    @property
    def username(self) -> str:
        return f"{self.first_name}.{self.last_name}".lower()

    @property
    def email(self) -> str:
        return f"{self.username}@{DEMO_EMAIL_DOMAIN}"

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


@dataclass(frozen=True)
class Kind:
    """Fourchettes de surface et de prix d'un type de bien, pour une transaction."""

    property_type: str
    transaction_type: str
    surfaces: tuple[int, int]
    prices: tuple[int, int]


@dataclass(frozen=True)
class ContactRequest:
    """Demande de contact reçue par une annonce."""

    sender: Account
    message: str
    is_read: bool
    age_days: float


@dataclass(frozen=True)
class Listing:
    """Annonce complète, prête à être enregistrée."""

    index: int
    owner: Account
    fields: dict[str, object]
    age_days: float
    scenes: tuple[str, ...]
    fans: tuple[Account, ...]
    requests: tuple[ContactRequest, ...]


OWNERS = (
    Account("Ama", "Mensah", "+228 90 00 00 01"),
    Account("Kossi", "Agbeko", "+228 90 00 00 02"),
    Account("Essi", "Lawson", "+228 90 00 00 03"),
    Account("Yao", "Tchalla", "+228 90 00 00 04"),
    Account("Afi", "Amouzou", "+228 90 00 00 05"),
)
VISITORS = (
    Account("Komlan", "Dossou", "+228 90 00 00 06"),
    Account("Akouvi", "Sodji", "+228 90 00 00 07"),
    # Sans téléphone ni favori : montre les états vides.
    Account("Mawuli", "Kpodar"),
)
ACCOUNTS = OWNERS + VISITORS
ACCOUNT_WITHOUT_FAVORITE = VISITORS[-1]

# Une ville sur deux est Lomé. Les longueurs des cycles (6 villes, 11 types,
# 5 propriétaires) sont premières entre elles : toutes les combinaisons sortent.
CITY_CYCLE = ("Lomé", "Kpalimé", "Lomé", "Kara", "Lomé", "Sokodé")
DISTRICTS = {
    "Lomé": ("Agoè", "Adidogomé", "Tokoin", "Bè", "Hédzranawoé", "Nyékonakpoè", "Baguida"),
    "Kpalimé": ("Kpodzi", "Nyivémé", "Zomayi"),
    "Kara": ("Tomdè", "Dongoyo", "Chaminade"),
    "Sokodé": ("Kpangalam", "Didaourè", "Komah"),
}
STREETS = (
    "rue des Flamboyants",
    "rue des Manguiers",
    "rue du Marché",
    "avenue de la Paix",
    "rue des Tisserands",
    "rue de la Mission",
)
# Part de la fourchette de prix appliquée à la ville : Lomé est la plus chère.
CITY_PRICE_FACTOR = {"Lomé": 1.0, "Kpalimé": 0.55, "Kara": 0.6, "Sokodé": 0.5}

KINDS = (
    Kind("appartement", "location", (55, 140), (90_000, 350_000)),
    Kind("villa", "vente", (200, 450), (60_000_000, 250_000_000)),
    Kind("studio", "location", (18, 40), (35_000, 90_000)),
    Kind("maison", "vente", (90, 220), (20_000_000, 70_000_000)),
    Kind("terrain", "vente", (300, 1_200), (3_000_000, 45_000_000)),
    Kind("maison", "location", (90, 220), (100_000, 300_000)),
    Kind("appartement", "vente", (55, 140), (18_000_000, 65_000_000)),
    Kind("villa", "location", (200, 450), (350_000, 1_200_000)),
    Kind("studio", "location", (18, 40), (35_000, 90_000)),
    Kind("terrain", "vente", (300, 1_200), (3_000_000, 45_000_000)),
    Kind("appartement", "location", (55, 140), (90_000, 350_000)),
)

HEADLINES = {
    "appartement": (
        "Appartement lumineux",
        "Appartement avec balcon",
        "Appartement rénové",
        "Appartement familial",
    ),
    "studio": ("Studio meublé", "Studio climatisé", "Studio avec kitchenette", "Studio calme"),
    "villa": (
        "Villa avec jardin",
        "Villa contemporaine",
        "Villa avec dépendance",
        "Villa d'architecte",
    ),
    "maison": (
        "Maison familiale",
        "Maison avec cour",
        "Maison de plain-pied",
        "Maison avec terrasse",
    ),
    "terrain": ("Terrain clôturé", "Terrain à bâtir", "Parcelle d'angle", "Terrain plat"),
}
DESCRIPTIONS = {
    "appartement": (
        "Séjour traversant, cuisine équipée et chambres côté cour. Les pièces sont "
        "ventilées naturellement grâce aux ouvertures sur deux façades.",
        "Bel appartement carrelé, avec placards dans les chambres et eau chaude. "
        "L'immeuble est gardé et dispose d'un parking.",
    ),
    "studio": (
        "Studio carrelé avec coin cuisine et douche intérieure. Compteur électrique "
        "individuel, idéal pour un étudiant ou un premier emploi.",
        "Petit logement bien agencé, dans une cour tranquille. Eau et électricité "
        "indépendantes, entrée privée.",
    ),
    "villa": (
        "Grand séjour ouvert sur le jardin, chambres avec salle d'eau et cuisine "
        "séparée. Forage, groupe électrogène et garage pour deux voitures.",
        "Volumes généreux, claustras en façade et terrasse ombragée. La propriété "
        "est clôturée, avec un logement pour le gardien.",
    ),
    "maison": (
        "Maison en bon état dans une concession clôturée. La cour permet de garer un "
        "véhicule et de recevoir en famille.",
        "Pièces spacieuses, cuisine intérieure et point d'eau dans la cour. Commerces "
        "et école accessibles à pied.",
    ),
    "terrain": (
        "Terrain borné et facile d'accès, adapté à une maison d'habitation. L'eau et "
        "l'électricité passent en bordure de parcelle.",
        "Parcelle dégagée sur une voie praticable toute l'année. Les documents "
        "peuvent être consultés lors de la visite.",
    ),
}
SCENES = {
    "appartement": ("living", "building", "bedroom", "kitchen", "bedroom"),
    "studio": ("bedroom", "kitchen", "building", "living", "bedroom"),
    "villa": ("villa", "living", "bedroom", "kitchen", "bedroom"),
    "maison": ("house", "living", "kitchen", "bedroom", "bedroom"),
    "terrain": ("plot", "plot", "plot", "plot", "plot"),
}
MESSAGES = (
    "Bonjour, ce bien est-il toujours disponible ? Je souhaite le visiter samedi.",
    "Bonjour, le prix est-il négociable ? Une réponse rapide m'aiderait.",
    "Bonjour, pouvez-vous m'indiquer la distance jusqu'à la route bitumée ?",
    "Bonjour, je cherche pour ma famille. Quels documents faut-il préparer ?",
    "Bonjour, une visite est-elle possible en semaine, après 17 heures ?",
    "Bonjour, l'eau et l'électricité sont-elles déjà raccordées ?",
)


def build_listings(count: int) -> list[Listing]:
    """Construit les ``count`` premières annonces du catalogue."""
    titles: set[tuple[str, str]] = set()
    favorites: Counter[Account] = Counter()
    return [_build_listing(index, titles, favorites) for index in range(count)]


def _build_listing(
    index: int, titles: set[tuple[str, str]], favorites: Counter[Account]
) -> Listing:
    """
    Construit une annonce à partir de son seul rang.

    ``titles`` et ``favorites`` ne dépendent que des annonces précédentes : le
    résultat ne change donc pas quand le catalogue s'allonge.
    """
    rng = random.Random(f"immo-demo:{index}")
    kind = KINDS[index % len(KINDS)]
    city = CITY_CYCLE[index % len(CITY_CYCLE)]
    owner = OWNERS[index % len(OWNERS)]
    district = rng.choice(DISTRICTS[city])
    # Sur 24 annonces : deux brouillons et deux annonces sans photo.
    is_published = index % 12 != 10
    has_photos = index % 12 != 5
    age_days = rng.uniform(1, MAX_AGE_DAYS)

    title = f"{rng.choice(HEADLINES[kind.property_type])} à {district}"
    if (owner.username, title) in titles:
        title = f"{title}, réf. {index + 1:03d}"
    titles.add((owner.username, title))

    surface = rng.randint(*kind.surfaces)
    bedrooms, bathrooms = _bedrooms_and_bathrooms(kind, surface)
    fields: dict[str, object] = {
        "title": title,
        "description": rng.choice(DESCRIPTIONS[kind.property_type]),
        "transaction_type": kind.transaction_type,
        "property_type": kind.property_type,
        "price": _price(rng, kind, city, surface),
        "surface": surface,
        "rooms": _rooms(kind, bedrooms),
        "bedrooms": bedrooms,
        "bathrooms": bathrooms,
        "address": f"{rng.randint(2, 180)} {rng.choice(STREETS)}, {district}",
        "city": city,
        "is_published": is_published,
    }
    scenes = SCENES[kind.property_type][: rng.randint(2, 5)] if has_photos else ()
    others = [account for account in ACCOUNTS if account != owner]

    fans: tuple[Account, ...] = ()
    requests: tuple[ContactRequest, ...] = ()
    if is_published:  # Un brouillon n'est visible que de son propriétaire.
        candidates = [
            account
            for account in others
            if account != ACCOUNT_WITHOUT_FAVORITE
            and favorites[account] < MAX_FAVORITES_PER_ACCOUNT
        ]
        fans = tuple(rng.sample(candidates, k=min(rng.randint(0, 3), len(candidates))))
        favorites.update(fans)
        senders = rng.sample(others, k=rng.randint(0, MAX_REQUESTS_PER_LISTING))
        messages = rng.sample(MESSAGES, k=len(senders))
        requests = tuple(
            ContactRequest(sender, message, rng.random() < 0.5, age_days * rng.uniform(0.05, 0.95))
            for sender, message in zip(senders, messages, strict=True)
        )
    return Listing(index, owner, fields, age_days, scenes, fans, requests)


def _price(rng: random.Random, kind: Kind, city: str, surface: int) -> int:
    """Prix arrondi, croissant avec la surface et plus bas hors de Lomé."""
    low, high = kind.prices
    smallest, largest = kind.surfaces
    position = 0.7 * (surface - smallest) / (largest - smallest) + 0.3 * rng.random()
    price = low + (high - low) * position * CITY_PRICE_FACTOR[city]
    step = 5_000 if kind.transaction_type == "location" else 500_000
    return round(price / step) * step


def _bedrooms_and_bathrooms(kind: Kind, surface: int) -> tuple[int, int]:
    """Nombre de chambres et de salles de bain cohérent avec la surface."""
    if kind.property_type == "terrain":
        return 0, 0
    if kind.property_type == "studio":
        return 1, 1
    if kind.property_type == "villa":
        return (4, 3) if surface < 320 else (5, 4)
    if surface < 80:
        return 2, 1
    return (3, 2) if surface < 150 else (4, 2)


def _rooms(kind: Kind, bedrooms: int) -> int:
    """Pièces : les chambres plus le séjour, sauf studio et terrain."""
    return bedrooms if kind.property_type in ("studio", "terrain") else bedrooms + 1
