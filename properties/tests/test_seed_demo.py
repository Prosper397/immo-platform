"""
Commande ``seed_demo`` : contenu, idempotence, sécurité et isolation.
"""

import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth.models import User
from django.core import mail
from django.core.management import CommandError, call_command
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from PIL import Image

from properties.demo import seeder
from properties.demo.catalog import ACCOUNTS, DEMO_EMAIL_DOMAIN, MAX_AGE_DAYS, build_listings
from properties.demo.pictures import SCENES, draw_picture
from properties.demo.seeder import seed_demo_data
from properties.forms import ContactForm, PropertyForm
from properties.images import validate_property_image
from properties.models import Contact, Favorite, Property, PropertyImage
from tests.factories import create_property, create_user, image_upload

REAL_MEDIA = settings.BASE_DIR / "media"


def files_in(folder: Path) -> set[Path]:
    """Liste tous les fichiers d'un dossier, même absent."""
    return {path for path in folder.rglob("*") if path.is_file()}


def small_picture(scene: str, listing: int, position: int):
    """Photo minuscule mais valide : les tests de comptage n'évaluent pas le dessin."""
    return image_upload(size=(320, 240))


class SeedDemoMixin:
    """Dossier média temporaire et dessin rapide, pour les deux lanceurs de tests."""

    def setUp(self) -> None:
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.media = Path(folder.name)
        overrides = override_settings(MEDIA_ROOT=self.media, DEBUG=True)
        overrides.enable()
        self.addCleanup(overrides.disable)
        patcher = mock.patch.object(seeder, "draw_picture", side_effect=small_picture)
        self.draw = patcher.start()
        self.addCleanup(patcher.stop)

    def seed(self, **options: object) -> str:
        """Lance la commande et retourne ce qu'elle affiche."""
        output = StringIO()
        call_command("seed_demo", stdout=output, no_color=True, **options)
        return output.getvalue()

    def snapshot(self) -> dict[str, list]:
        """État complet des tables concernées et du dossier média."""
        return {
            "users": list(User.objects.order_by("pk").values()),
            "listings": list(Property.objects.order_by("pk").values()),
            "pictures": list(PropertyImage.objects.order_by("pk").values()),
            "favorites": list(Favorite.objects.order_by("pk").values()),
            "contacts": list(Contact.objects.order_by("pk").values()),
            "files": sorted(files_in(self.media)),
        }


class CatalogTests(SimpleTestCase):
    """Le catalogue seul, sans base."""

    def test_longer_catalog_keeps_its_beginning(self) -> None:
        self.assertEqual(build_listings(30)[:24], build_listings(24))

    def test_listings_are_unique_up_to_the_maximum(self) -> None:
        keys = {(item.owner, item.fields["title"]) for item in build_listings(500)}
        self.assertEqual(len(keys), 500)

    def test_listings_respect_the_public_form_rules(self) -> None:
        for listing in build_listings(60):
            with self.subTest(index=listing.index):
                self.assertEqual(PropertyForm(listing.fields).errors, {})

    def test_default_catalog_covers_cities_types_and_transactions(self) -> None:
        fields = [listing.fields for listing in build_listings(24)]
        self.assertEqual({f["city"] for f in fields}, {"Lomé", "Kara", "Sokodé", "Kpalimé"})
        self.assertEqual({f["property_type"] for f in fields}, set(dict(Property.TYPE_CHOICES)))
        self.assertEqual({f["transaction_type"] for f in fields}, {"location", "vente"})

    def test_drafts_have_no_visitor_activity(self) -> None:
        drafts = [item for item in build_listings(24) if not item.fields["is_published"]]
        self.assertEqual(len(drafts), 2)
        self.assertFalse(any(draft.fans or draft.requests for draft in drafts))

    def test_no_one_likes_or_contacts_their_own_listing(self) -> None:
        for listing in build_listings(100):
            people = {*listing.fans, *(request.sender for request in listing.requests)}
            self.assertNotIn(listing.owner, people)

    def test_requests_respect_the_contact_form_rules(self) -> None:
        for listing in build_listings(24):
            for request in listing.requests:
                sender = request.sender
                form = ContactForm(
                    {
                        "name": sender.full_name,
                        "email": sender.email,
                        "phone": sender.phone,
                        "message": request.message,
                    }
                )
                self.assertEqual(form.errors, {})


class PictureTests(SimpleTestCase):
    """Dessin réel des photos."""

    def test_every_scene_is_a_valid_upload(self) -> None:
        formats = set()
        for position, scene in enumerate(SCENES):
            with self.subTest(scene=scene):
                picture = draw_picture(scene, 0, position)
                validate_property_image(picture)
                with Image.open(picture) as image:
                    self.assertEqual(image.size, (1200, 800))
                    formats.add(image.format)
        self.assertEqual(formats, {"JPEG", "PNG", "WEBP"})


class SeedDemoCommandTests(SeedDemoMixin, TestCase):
    """Exécution normale et relances."""

    def test_default_run_creates_the_whole_dataset(self) -> None:
        self.seed()
        listings = build_listings(24)
        self.assertEqual(User.objects.count(), len(ACCOUNTS))
        self.assertEqual(Property.objects.count(), 24)
        self.assertEqual(Property.objects.filter(is_published=True).count(), 22)
        self.assertEqual(Property.objects.filter(images=None).count(), 2)
        self.assertEqual(PropertyImage.objects.count(), sum(len(x.scenes) for x in listings))
        self.assertEqual(Favorite.objects.count(), sum(len(x.fans) for x in listings))
        self.assertEqual(Contact.objects.count(), sum(len(x.requests) for x in listings))
        self.assertEqual(set(Contact.objects.values_list("is_read", flat=True)), {True, False})

    def test_public_list_has_three_pages(self) -> None:
        self.seed()
        # La barre de debug, liée à DEBUG=True, n'est pas installée pendant les tests.
        with override_settings(DEBUG=False):
            response = self.client.get("/annonces/")
        self.assertEqual(response.context["paginator"].num_pages, 3)

    def test_each_illustrated_listing_has_one_main_picture(self) -> None:
        self.seed(count=5)
        for property_ in Property.objects.all():
            self.assertEqual(property_.images.filter(is_main=True).count(), 1)

    def test_dates_are_spread_and_requests_follow_publication(self) -> None:
        self.seed(count=10)
        dates = Property.objects.values_list("created_at", flat=True)
        self.assertEqual(len(set(dates)), 10)
        self.assertLessEqual((max(dates) - min(dates)).days, MAX_AGE_DAYS)
        for contact in Contact.objects.select_related("property"):
            self.assertGreater(contact.created_at, contact.property.created_at)

    def test_second_run_changes_nothing(self) -> None:
        self.seed(count=6)
        before = self.snapshot()
        output = self.seed(count=6)
        self.assertEqual(self.snapshot(), before)
        self.assertIn("0 comptes, 0 annonces", output)

    def test_count_grows_from_24_to_30_and_never_shrinks(self) -> None:
        self.seed(count=24)
        first = set(Property.objects.values_list("pk", flat=True))

        self.seed(count=30)
        self.assertEqual(Property.objects.count(), 30)
        self.assertLess(first, set(Property.objects.values_list("pk", flat=True)))

        before = self.snapshot()
        self.seed(count=10)
        self.assertEqual(self.snapshot(), before)

    def test_manual_changes_are_kept(self) -> None:
        self.seed(count=2)
        property_ = Property.objects.latest("pk")
        property_.price = 123_456_789
        property_.save()
        Favorite.objects.all().delete()
        self.seed(count=2)
        property_.refresh_from_db()
        self.assertEqual(property_.price, 123_456_789)
        self.assertFalse(Favorite.objects.exists())

    def test_existing_data_is_untouched(self) -> None:
        mine = create_property(create_user("prosper"), title="Mon annonce")
        self.seed(count=3)
        mine.refresh_from_db()
        self.assertEqual(mine.title, "Mon annonce")
        self.assertEqual(Property.objects.count(), 4)

    def test_no_email_is_sent(self) -> None:
        self.seed(count=6)
        self.assertTrue(Contact.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_count_out_of_range_is_refused(self) -> None:
        for count in (0, -1, 501):
            with self.subTest(count=count), self.assertRaisesMessage(CommandError, "--count"):
                self.seed(count=count)
        self.assertFalse(User.objects.exists())


class AccountConflictTests(SeedDemoMixin, TestCase):
    """Un vrai compte ne doit jamais être réutilisé."""

    def test_taken_username_stops_before_any_write(self) -> None:
        # Le dernier compte du catalogue : les précédents ne doivent pas être créés.
        create_user(ACCOUNTS[-1].username, email="vraie.personne@example.com")
        before = self.snapshot()
        with (
            mock.patch.object(seeder.User.objects, "create_user") as create,
            self.assertRaisesMessage(CommandError, ACCOUNTS[-1].username),
        ):
            self.seed(count=3, password="nouveau-secret")
        create.assert_not_called()
        self.draw.assert_not_called()
        self.assertEqual(self.snapshot(), before)


class PasswordTests(SeedDemoMixin, TestCase):
    """Mot de passe généré ou fourni."""

    def test_generated_password_works_and_is_shown_once(self) -> None:
        with (
            mock.patch.object(seeder.secrets, "token_urlsafe", return_value="Secret-Genere-1"),
            self.assertNoLogs(),
        ):
            first, second = self.seed(count=1), self.seed(count=1)
        self.assertEqual(first.count("Secret-Genere-1"), 1)
        self.assertNotIn("Secret-Genere-1", second)
        for user in User.objects.all():
            self.assertTrue(user.check_password("Secret-Genere-1"))
            self.assertNotIn("Secret-Genere-1", user.password)

    def test_generated_password_is_hidden_from_report_repr(self) -> None:
        report = seed_demo_data(1)
        self.assertTrue(report.generated_password)
        self.assertNotIn(report.generated_password, repr(report))

    def test_given_password_applies_to_existing_accounts_and_is_not_shown(self) -> None:
        self.seed(count=1)
        output = self.seed(count=1, password="choisi-en-dev")
        self.assertNotIn("choisi-en-dev", output)
        self.assertTrue(all(u.check_password("choisi-en-dev") for u in User.objects.all()))

    def test_run_without_password_keeps_the_current_one(self) -> None:
        self.seed(count=1, password="choisi-en-dev")
        self.seed(count=2)
        self.assertTrue(all(u.check_password("choisi-en-dev") for u in User.objects.all()))

    def test_blank_password_is_refused(self) -> None:
        with self.assertRaisesMessage(CommandError, "vide"):
            self.seed(count=1, password=" ")

    def test_demo_accounts_have_no_privilege(self) -> None:
        self.seed(count=1)
        self.assertFalse(User.objects.filter(is_staff=True).exists())
        self.assertFalse(User.objects.filter(is_superuser=True).exists())
        self.assertTrue(all(u.email.endswith(f"@{DEMO_EMAIL_DOMAIN}") for u in User.objects.all()))


class ProductionGuardTests(SeedDemoMixin, TestCase):
    """DEBUG=False signale un environnement de production."""

    def setUp(self) -> None:
        super().setUp()
        overrides = override_settings(DEBUG=False)
        overrides.enable()
        self.addCleanup(overrides.disable)

    def test_refused_by_default(self) -> None:
        with self.assertRaisesMessage(CommandError, "--allow-production"):
            self.seed(count=1)
        self.assertFalse(User.objects.exists())

    def test_accepted_with_the_option(self) -> None:
        self.seed(count=1, allow_production=True)
        self.assertEqual(Property.objects.count(), 1)

    def test_password_is_refused_even_with_the_option(self) -> None:
        with self.assertRaisesMessage(CommandError, "réservé au développement"):
            self.seed(count=1, allow_production=True, password="choisi-en-dev")
        self.assertFalse(User.objects.exists())


class RollbackTests(SeedDemoMixin, TransactionTestCase):
    """
    Fichiers et transactions.

    ``TransactionTestCase`` exécute de vrais commits et rollbacks, donc aussi les
    rappels ``on_commit`` dont dépend le signal ``post_delete``.
    """

    def test_failed_run_removes_its_files_and_only_its_files(self) -> None:
        self.seed(count=2)
        before = self.snapshot()
        self.assertTrue(before["files"])

        written_before_failure = []
        original_save = PropertyImage.save

        def failing_save(photo: PropertyImage, *args: object, **kwargs: object) -> None:
            written_before_failure.append(self.media / photo.image.name)
            if len(written_before_failure) == 3:
                raise IntegrityError("panne simulée")
            original_save(photo, *args, **kwargs)

        with (
            mock.patch.object(PropertyImage, "save", failing_save),
            self.assertRaisesMessage(IntegrityError, "panne simulée"),
        ):
            self.seed(count=4)

        self.assertEqual(len(written_before_failure), 3)
        self.assertFalse(any(path.exists() for path in written_before_failure))
        self.assertEqual(self.snapshot(), before)

    def test_first_run_can_be_retried_after_a_failure(self) -> None:
        self.draw.side_effect = [small_picture("", 0, 0), OSError("disque plein")]
        with self.assertRaises(OSError):
            self.seed(count=2)
        self.assertFalse(User.objects.exists())
        self.assertEqual(files_in(self.media), set())

        self.draw.side_effect = small_picture
        self.seed(count=2)
        self.assertEqual(Property.objects.count(), 2)

    def test_rolled_back_deletion_keeps_files_despite_post_delete(self) -> None:
        """Le signal est bien émis, mais n'efface rien tant que rien n'est validé."""
        self.seed(count=2)
        before = self.snapshot()

        with self.assertRaisesMessage(RuntimeError, "annulation"), transaction.atomic():
            deleted, details = Property.objects.all().delete()
            self.assertEqual(details["properties.PropertyImage"], len(before["pictures"]))
            raise RuntimeError("annulation")
        self.assertEqual(self.snapshot(), before)

        # Contre-épreuve : la même suppression validée efface les fichiers.
        Property.objects.all().delete()
        self.assertEqual(files_in(self.media), set())


class MediaIsolationTests(SeedDemoMixin, TestCase):
    """Les tests ne doivent jamais écrire dans le vrai dossier ``media/``."""

    def test_real_media_folder_is_untouched(self) -> None:
        before = {path: path.stat().st_mtime_ns for path in files_in(REAL_MEDIA)}
        self.seed(count=3)
        after = {path: path.stat().st_mtime_ns for path in files_in(REAL_MEDIA)}
        self.assertEqual(after, before)

        stored = [Path(photo.image.path) for photo in PropertyImage.objects.all()]
        self.assertTrue(stored)
        self.assertEqual(files_in(self.media), set(stored))
        self.assertFalse(any(path.is_relative_to(REAL_MEDIA) for path in stored))
