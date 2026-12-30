"""
Services : photos, atomicité, favoris et demandes de contact.
"""

from pathlib import Path
from smtplib import SMTPException
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.core import mail
from django.core.exceptions import PermissionDenied
from django.test import TestCase, override_settings

from properties import services
from properties.forms import ContactForm, PropertyForm, PropertyImageFormSet
from properties.models import Contact, Favorite, Property
from tests.factories import create_property, create_user, image_upload, property_payload


def stored_files() -> list[Path]:
    """Fichiers présents dans le dossier média temporaire."""
    return [path for path in Path(settings.MEDIA_ROOT).rglob("*") if path.is_file()]


class PropertyPhotoServiceTests(TestCase):
    """Création, remplacement et suppression des photos."""

    def setUp(self) -> None:
        # Dossier propre à chaque test, quel que soit le lanceur : on y compte
        # les fichiers, il doit donc être vide au départ.
        media_root = self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=media_root))
        self.owner = create_user("proprietaire")

    def create_with_photos(self, count: int, **fields: object) -> Property:
        """Crée une annonce avec ``count`` photos en passant par le service."""
        files = {f"images-{index}-image": image_upload() for index in range(count)}
        data = property_payload(photos=count, **fields)
        form, formset = PropertyForm(data), PropertyImageFormSet(data, files)
        self.assertTrue(form.is_valid() and formset.is_valid(), (form.errors, formset.errors))
        return services.create_property_with_images(self.owner, form, formset)

    def edit(self, property_: Property, files: dict | None = None, **fields: object) -> None:
        """Soumet le formset des photos existantes."""
        photos = list(property_.images.all())
        data = property_payload(photos=len(photos), initial=len(photos))
        for index, photo in enumerate(photos):
            data[f"images-{index}-id"] = photo.pk
            data[f"images-{index}-property"] = property_.pk
            if photo.is_main:
                data[f"images-{index}-is_main"] = "on"
        data.update(fields)
        form = PropertyForm(data, instance=property_)
        formset = PropertyImageFormSet(data, files or {}, instance=property_)
        self.assertTrue(form.is_valid() and formset.is_valid(), (form.errors, formset.errors))
        with self.captureOnCommitCallbacks(execute=True):
            services.update_property_with_images(form, formset)

    def test_photos_are_stored_as_webp(self) -> None:
        self.create_with_photos(2)
        self.assertEqual([path.suffix for path in stored_files()], [".webp", ".webp"])

    def test_first_photo_becomes_main_when_none_is_chosen(self) -> None:
        property_ = self.create_with_photos(2)
        self.assertEqual([photo.is_main for photo in property_.images.all()], [True, False])

    def test_only_one_main_photo_when_several_are_checked(self) -> None:
        property_ = self.create_with_photos(
            2, **{"images-0-is_main": "on", "images-1-is_main": "on"}
        )
        self.assertEqual(property_.images.filter(is_main=True).count(), 1)

    def test_newly_checked_photo_replaces_previous_main(self) -> None:
        property_ = self.create_with_photos(2)
        second = property_.images.last()
        self.edit(property_, **{"images-1-is_main": "on"})
        self.assertEqual(property_.images.get(is_main=True), second)

    def test_replacing_a_photo_removes_the_old_file(self) -> None:
        property_ = self.create_with_photos(1)
        before = stored_files()
        self.edit(property_, files={"images-0-image": image_upload()})
        after = stored_files()
        self.assertEqual(len(after), 1)
        self.assertNotEqual(before, after)

    def test_deleting_main_photo_removes_file_and_promotes_another(self) -> None:
        property_ = self.create_with_photos(2)
        self.edit(property_, **{"images-0-DELETE": "on"})
        self.assertTrue(property_.images.get().is_main)
        self.assertEqual(len(stored_files()), 1)

    def test_deleting_a_property_removes_its_files(self) -> None:
        property_ = self.create_with_photos(2)
        with self.captureOnCommitCallbacks(execute=True):
            property_.delete()
        self.assertEqual(stored_files(), [])

    def test_failure_leaves_neither_rows_nor_files(self) -> None:
        with (
            patch("properties.services._ensure_single_main_image", side_effect=RuntimeError),
            self.assertRaises(RuntimeError),
        ):
            self.create_with_photos(2)
        self.assertFalse(Property.objects.exists())
        self.assertEqual(stored_files(), [])


class FavoriteServiceTests(TestCase):
    """Bascule d'un favori."""

    def test_toggle_returns_the_new_state(self) -> None:
        user = create_user("visiteur")
        property_ = create_property(create_user("proprietaire"))
        self.assertTrue(services.toggle_favorite(user, property_))
        self.assertFalse(services.toggle_favorite(user, property_))
        self.assertFalse(Favorite.objects.exists())


class ContactServiceTests(TestCase):
    """Enregistrement et notification d'une demande."""

    def setUp(self) -> None:
        self.owner = create_user("proprietaire")
        self.property = create_property(self.owner)

    def submit(self, sender: object) -> Contact:
        """Soumet une demande valide."""
        form = ContactForm({"name": "Ama", "email": "ama@example.com", "message": "Bonjour"})
        self.assertTrue(form.is_valid())
        return services.submit_contact_request(self.property, form, sender)

    def test_owner_is_notified_and_can_reply(self) -> None:
        self.submit(AnonymousUser())
        self.assertEqual(mail.outbox[0].to, ["proprietaire@example.com"])
        self.assertEqual(mail.outbox[0].reply_to, ["ama@example.com"])

    def test_line_break_in_title_does_not_break_the_email(self) -> None:
        self.property.title = "Studio\r\nBcc: pirate@example.com"
        self.submit(AnonymousUser())
        self.assertNotIn("\n", mail.outbox[0].subject)

    def test_mail_failure_keeps_the_request_and_is_logged(self) -> None:
        with (
            patch("properties.services.EmailMessage.send", side_effect=SMTPException("panne")),
            self.assertLogs("properties.services", "ERROR"),
        ):
            self.submit(AnonymousUser())
        self.assertEqual(Contact.objects.count(), 1)

    def test_owner_cannot_contact_himself(self) -> None:
        with self.assertRaises(PermissionDenied):
            self.submit(self.owner)
        self.client.force_login(self.owner)
        response = self.client.post(
            self.property.get_absolute_url(),
            {"name": "Moi", "email": "moi@example.com", "message": "Test"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Contact.objects.exists())
