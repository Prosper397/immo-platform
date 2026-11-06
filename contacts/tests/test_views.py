"""
Tests des vues de l'application contacts — Immo Platform
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from properties.models import Contact, Property


class ContactListViewTests(TestCase):
    """GET/POST /contacts/ — boîte de réception des demandes."""

    def setUp(self):
        self.owner = User.objects.create_user(username="owner_c1", password="s3curePass!23")
        self.property = Property.objects.create(
            owner=self.owner,
            title="Annonce test",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=1000,
            surface=25,
            address="1 Rue A",
            city="Lomé",
            is_published=True,
        )
        self.contact = Contact.objects.create(
            property=self.property,
            name="Jean",
            email="jean@example.com",
            message="Bonjour",
        )

    def test_list_requires_authentication(self):
        response = self.client.get(reverse("contacts:list"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login")))

    def test_list_returns_200_for_owner(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("contacts:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jean")

    def test_list_filter_unread(self):
        self.client.force_login(self.owner)
        self.contact.is_read = True
        self.contact.save()
        response = self.client.get(reverse("contacts:list"), {"filter": "unread"})
        self.assertEqual(response.status_code, 200)


class ContactDetailViewTests(TestCase):
    """GET /contacts/<pk>/ — détail (marque lu à la consultation)."""

    def setUp(self):
        self.owner = User.objects.create_user(username="owner_c2", password="s3curePass!23")
        self.property = Property.objects.create(
            owner=self.owner,
            title="Annonce test 2",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=1000,
            surface=25,
            address="1 Rue A",
            city="Lomé",
            is_published=True,
        )
        self.contact = Contact.objects.create(
            property=self.property,
            name="Marie",
            email="marie@example.com",
            message="Bonjour",
        )

    def test_get_marks_contact_as_read(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("contacts:detail", args=[self.contact.pk]))
        self.assertEqual(response.status_code, 200)
        self.contact.refresh_from_db()
        self.assertTrue(self.contact.is_read)

    def test_detail_forbidden_for_non_owner(self):
        stranger = User.objects.create_user(username="stranger_c1", password="s3curePass!23")
        self.client.force_login(stranger)
        response = self.client.get(reverse("contacts:detail", args=[self.contact.pk]))
        self.assertEqual(response.status_code, 403)


class ContactDeleteViewTests(TestCase):
    """DELETE /contacts/<pk>/supprimer/ — suppression."""

    def setUp(self):
        self.owner = User.objects.create_user(username="owner_c3", password="s3curePass!23")
        self.property = Property.objects.create(
            owner=self.owner,
            title="Annonce test 3",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=1000,
            surface=25,
            address="1 Rue A",
            city="Lomé",
            is_published=True,
        )
        self.contact = Contact.objects.create(
            property=self.property,
            name="Paul",
            email="paul@example.com",
            message="Bonjour",
        )

    def test_delete_requires_authentication(self):
        response = self.client.get(reverse("contacts:delete", args=[self.contact.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login")))

    def test_owner_can_delete(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("contacts:delete", args=[self.contact.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Contact.objects.filter(pk=self.contact.pk).exists())


class ContactMarkReadUnreadViewTests(TestCase):
    """POST /contacts/<pk>/lue/ et /non-lue/ — marquer comme lu/non lu."""

    def setUp(self):
        self.owner = User.objects.create_user(username="owner_c4", password="s3curePass!23")
        self.property = Property.objects.create(
            owner=self.owner,
            title="Annonce test 4",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=1000,
            surface=25,
            address="1 Rue A",
            city="Lomé",
            is_published=True,
        )
        self.contact = Contact.objects.create(
            property=self.property,
            name="Sophie",
            email="sophie@example.com",
            message="Bonjour",
        )

    def test_mark_as_read(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("contacts:mark_read", args=[self.contact.pk]))
        self.assertEqual(response.status_code, 302)
        self.contact.refresh_from_db()
        self.assertTrue(self.contact.is_read)

    def test_mark_as_unread(self):
        self.contact.is_read = True
        self.contact.save()
        self.client.force_login(self.owner)
        response = self.client.post(reverse("contacts:mark_unread", args=[self.contact.pk]))
        self.assertEqual(response.status_code, 302)
        self.contact.refresh_from_db()
        self.assertFalse(self.contact.is_read)


class ContactSendViewTests(TestCase):
    """POST /contacts/envoyer/<pk>/ — envoi d'une demande de contact."""

    def setUp(self):
        self.owner = User.objects.create_user(username="owner_c5", password="s3curePass!23")
        self.property = Property.objects.create(
            owner=self.owner,
            title="Annonce test 5",
            description="Description",
            transaction_type="location",
            property_type="studio",
            price=1000,
            surface=25,
            address="1 Rue A",
            city="Lomé",
            is_published=True,
        )

    def test_send_contact_creates_inquiry(self):
        response = self.client.post(
            reverse("contacts:send", args=[self.property.pk]),
            {
                "name": "Jean Dupont",
                "email": "jean@example.com",
                "phone": "2290000000",
                "message": "Bonjour, je suis intéressé.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Contact.objects.filter(property=self.property, email="jean@example.com").exists()
        )

    def test_send_contact_invalid_does_not_create_inquiry(self):
        response = self.client.post(
            reverse("contacts:send", args=[self.property.pk]),
            {"name": "", "email": "invalid-email", "message": ""},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Contact.objects.exists())
