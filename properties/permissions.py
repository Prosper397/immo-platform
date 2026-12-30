"""
Permissions — droits portés par l'annonce, sans type de compte distinct.
"""

from operator import attrgetter

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class OwnerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Réserve une vue d'objet à son propriétaire.

    Un visiteur anonyme est envoyé vers la connexion, un autre utilisateur
    reçoit une erreur 403. ``owner_id_path`` indique comment atteindre
    l'identifiant du propriétaire depuis l'objet.
    """

    owner_id_path: str = "owner_id"

    def test_func(self) -> bool:
        """Compare le propriétaire de l'objet à l'utilisateur connecté."""
        return attrgetter(self.owner_id_path)(self.get_object()) == self.request.user.pk
