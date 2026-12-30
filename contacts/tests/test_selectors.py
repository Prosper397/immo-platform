"""
Sélecteurs de la messagerie.
"""

from django.test import TestCase

from contacts.selectors import InboxCounts, inbox, inbox_counts
from tests.factories import create_contact, create_property, create_user


class InboxTests(TestCase):
    """Un propriétaire ne voit que ses demandes."""

    def setUp(self) -> None:
        self.owner = create_user("proprietaire")
        property_ = create_property(self.owner)
        self.unread = create_contact(property_, name="Ama")
        self.read = create_contact(property_, name="Kofi", is_read=True)
        create_contact(create_property(create_user("voisin")), name="Étranger")

    def test_filters(self) -> None:
        self.assertEqual(list(inbox(self.owner)), [self.read, self.unread])
        self.assertEqual(list(inbox(self.owner, state="unread")), [self.unread])
        self.assertEqual(list(inbox(self.owner, state="read")), [self.read])
        self.assertEqual(list(inbox(self.owner, query="kof")), [self.read])

    def test_counts(self) -> None:
        self.assertEqual(inbox_counts(self.owner), InboxCounts(total=2, unread=1, read=1))
