"""
Commande ``seed_demo`` : options et affichage uniquement.

La logique est dans ``properties/demo/seeder.py``.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from properties.demo.catalog import OWNERS, VISITORS
from properties.demo.seeder import DemoAccountConflict, SeedReport, seed_demo_data

DEFAULT_COUNT = 24
MAX_COUNT = 500


class Command(BaseCommand):
    """Remplit la base avec des données de démonstration."""

    help = (
        "Crée des comptes, annonces, photos, favoris et demandes de démonstration. "
        "Relançable : rien n'est dupliqué, écrasé ni supprimé."
    )
    requires_migrations_checks = True

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--count",
            type=int,
            default=DEFAULT_COUNT,
            help=f"Nombre total d'annonces à garantir, de 1 à {MAX_COUNT} (défaut : %(default)s).",
        )
        parser.add_argument(
            "--password",
            help=(
                "Développement uniquement : mot de passe de tous les comptes démo. Il reste "
                "dans l'historique du terminal ; ne l'écrivez jamais dans un script commité. "
                "Sans cette option, il est généré et affiché une seule fois."
            ),
        )
        parser.add_argument(
            "--allow-production",
            action="store_true",
            help="Autorise l'exécution quand DEBUG=False.",
        )

    def handle(self, *args: object, **options: object) -> None:
        count, password = options["count"], options["password"]
        self._check_options(count, password, options["allow_production"])
        self.stdout.write("Création en cours, environ une minute pour 24 annonces…")
        try:
            report = seed_demo_data(count, password)
        except DemoAccountConflict as error:
            raise CommandError(str(error)) from error
        self._display(report)

    def _check_options(self, count: int, password: str | None, allow_production: bool) -> None:
        """Refuse une utilisation dangereuse avant tout accès à la base."""
        if not settings.DEBUG:
            if not allow_production:
                raise CommandError(
                    "Refus : DEBUG=False, cet environnement ressemble à une production. "
                    "Ajoutez --allow-production si c'est volontaire."
                )
            if password is not None:
                raise CommandError(
                    "--password est réservé au développement. Retirez cette option : "
                    "un mot de passe aléatoire sera généré."
                )
        if not 1 <= count <= MAX_COUNT:
            raise CommandError(f"--count doit être compris entre 1 et {MAX_COUNT}.")
        if password is not None and not password.strip():
            raise CommandError("--password ne peut pas être vide.")

    def _display(self, report: SeedReport) -> None:
        """Affiche le bilan, puis le mot de passe s'il vient d'être généré."""
        self.stdout.write(
            self.style.SUCCESS(
                f"Créés : {report.accounts} comptes, {report.listings} annonces, "
                f"{report.pictures} photos, {report.favorites} favoris, "
                f"{report.requests} demandes de contact."
            )
        )
        self.stdout.write(f"Annonces des comptes démo en base : {report.total_listings}.")
        self.stdout.write(
            f"Connexion : {OWNERS[0].username} (propriétaire) ou "
            f"{VISITORS[0].username} (visiteur)."
        )
        # stdout et non logging : le mot de passe ne doit finir dans aucun journal.
        if report.generated_password:
            self.stdout.write(
                self.style.WARNING(
                    f"Mot de passe des {report.accounts} comptes créés : "
                    f"{report.generated_password}\nNotez-le, il ne sera plus affiché."
                )
            )
