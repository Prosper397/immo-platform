"""
Vues de l'application properties — Immo Platform.

Une vue traduit HTTP : elle valide un formulaire, délègue la lecture à un
sélecteur ou l'écriture à un service, puis choisit la réponse.
"""

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
    View,
)

from properties import selectors, services
from properties.forms import ContactForm, PropertyFilterForm, PropertyForm, PropertyImageFormSet
from properties.models import Favorite, Property
from properties.permissions import OwnerRequiredMixin


class HomeView(ListView):
    """Page d'accueil : dernières annonces publiées."""

    template_name = "properties/home.html"
    context_object_name = "properties"
    paginate_by = 6

    def get_queryset(self) -> QuerySet[Property]:
        """Annonces publiées, les plus récentes d'abord."""
        return selectors.latest_properties()

    def get_context_data(self, **kwargs: object) -> dict:
        """Ajoute les types de bien proposés en accès direct."""
        return super().get_context_data(property_types=Property.TYPE_CHOICES, **kwargs)


class PropertyListView(ListView):
    """Liste des annonces avec filtres, recherche et tri."""

    template_name = "properties/property_list.html"
    context_object_name = "properties"
    paginate_by = 9

    def get_queryset(self) -> QuerySet[Property]:
        """Annonces correspondant aux critères valides de l'URL."""
        self.filter_form = PropertyFilterForm(self.request.GET)
        return selectors.search_properties(self.filter_form.valid_filters())

    def get_context_data(self, **kwargs: object) -> dict:
        """Ajoute le formulaire de filtres et les critères actifs."""
        return super().get_context_data(
            filter_form=self.filter_form,
            active_filters=self.filter_form.active_filters(),
            **kwargs,
        )


class PropertyDetailView(DetailView):
    """Fiche d'une annonce, avec son formulaire de contact."""

    template_name = "properties/property_detail.html"
    context_object_name = "property"

    def get_queryset(self) -> QuerySet[Property]:
        """Annonces publiées, plus les brouillons de l'utilisateur."""
        return selectors.visible_properties(self.request.user)

    def get_context_data(self, **kwargs: object) -> dict:
        """Ajoute le formulaire de contact et l'état favori."""
        kwargs.setdefault("contact_form", ContactForm())
        kwargs["is_favorite"] = selectors.is_favorite(self.request.user, self.object)
        return super().get_context_data(**kwargs)

    def post(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """Envoie une demande de contact, ou réaffiche la saisie et ses erreurs."""
        self.object = self.get_object()
        form = ContactForm(request.POST)
        if form.is_valid():
            services.submit_contact_request(self.object, form, request.user)
            messages.success(request, "Votre message a bien été envoyé au propriétaire.")
            return redirect(self.object)
        return self.render_to_response(self.get_context_data(contact_form=form))


class PropertyImageFormSetMixin:
    """
    Valide ensemble l'annonce et ses photos (création et modification).

    Les vues filles définissent ``get_edited_object`` et ``save``.
    """

    object: Property | None

    def get_edited_object(self) -> Property | None:
        """Annonce modifiée, ou None lors d'une création."""
        raise NotImplementedError

    def save(self, form: PropertyForm, formset: forms.BaseInlineFormSet) -> Property:
        """Enregistre l'annonce et ses photos."""
        raise NotImplementedError

    def get_image_formset(self) -> forms.BaseInlineFormSet:
        """Construit le formset photo lié à la requête et à l'annonce courantes."""
        return PropertyImageFormSet(
            self.request.POST or None,
            self.request.FILES or None,
            instance=self.object,
        )

    def get_context_data(self, **kwargs: object) -> dict:
        """Ajoute le formset photo, en conservant celui qui porte les erreurs."""
        if "image_formset" not in kwargs:
            kwargs["image_formset"] = self.get_image_formset()
        return super().get_context_data(**kwargs)

    def post(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """Enregistre si les deux formulaires sont valides, sinon les réaffiche."""
        self.object = self.get_edited_object()
        form = self.get_form()
        formset = self.get_image_formset()
        # Liste et non ``and`` : les deux validations s'exécutent, pour afficher
        # toutes les erreurs en une fois.
        if all([form.is_valid(), formset.is_valid()]):
            return redirect(self.save(form, formset))
        return self.render_to_response(self.get_context_data(form=form, image_formset=formset))


class PropertyCreateView(LoginRequiredMixin, PropertyImageFormSetMixin, CreateView):
    """Création d'une annonce (tout utilisateur connecté)."""

    model = Property
    form_class = PropertyForm
    template_name = "properties/property_form.html"

    def get_edited_object(self) -> None:
        """Une création ne part d'aucune annonce existante."""
        return None

    def save(self, form: PropertyForm, formset: forms.BaseInlineFormSet) -> Property:
        """Crée l'annonce pour l'utilisateur connecté."""
        property_ = services.create_property_with_images(self.request.user, form, formset)
        messages.success(
            self.request,
            (
                "Annonce publiée avec succès !"
                if property_.is_published
                else "Brouillon enregistré. Vous seul pouvez le consulter."
            ),
        )
        return property_


class PropertyUpdateView(OwnerRequiredMixin, PropertyImageFormSetMixin, UpdateView):
    """Modification d'une annonce et de ses photos (propriétaire seul)."""

    model = Property
    form_class = PropertyForm
    template_name = "properties/property_form.html"

    def get_edited_object(self) -> Property:
        """Annonce désignée par l'URL."""
        return self.get_object()

    def save(self, form: PropertyForm, formset: forms.BaseInlineFormSet) -> Property:
        """Enregistre les modifications."""
        property_ = services.update_property_with_images(form, formset)
        messages.success(self.request, "Annonce mise à jour.")
        return property_


class PropertyDeleteView(OwnerRequiredMixin, DeleteView):
    """Suppression d'une annonce (propriétaire seul)."""

    model = Property
    template_name = "properties/property_confirm_delete.html"
    success_url = reverse_lazy("properties:list")


class PropertyFavoriteToggleView(LoginRequiredMixin, View):
    """Ajoute ou retire une annonce des favoris de l'utilisateur connecté."""

    def post(self, request: HttpRequest, pk: int) -> HttpResponseRedirect:
        """Bascule le favori, puis revient à la page d'origine ou à la fiche."""
        property_ = get_object_or_404(selectors.visible_properties(request.user), pk=pk)
        services.toggle_favorite(request.user, property_)

        next_url: str = request.POST.get("next", "")
        # Refuse une URL externe : évite une redirection ouverte.
        if url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return redirect(next_url)
        return redirect(property_)


class PropertyFavoritesListView(LoginRequiredMixin, ListView):
    """Annonces favorites de l'utilisateur connecté."""

    template_name = "properties/favorites.html"
    context_object_name = "favorites"
    paginate_by = 12

    def get_queryset(self) -> QuerySet[Favorite]:
        """Favoris encore consultables, les plus récents d'abord."""
        return selectors.visible_favorites(self.request.user)
