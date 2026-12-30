"""
Vues de l'application properties — Immo Platform
"""

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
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

from .forms import ContactForm, PropertyFilterForm, PropertyForm, PropertyImageFormSet
from .models import Contact, Favorite, Property
from .services import (
    create_contact_request,
    create_property_with_images,
    send_contact_email,
    update_property_with_images,
)


class HomeView(ListView):
    """
    Page d'accueil : liste des annonces publiées (paginée).
    """

    model = Property
    template_name = "properties/home.html"
    context_object_name = "properties"
    paginate_by = 6

    def get_queryset(self) -> QuerySet[Property]:
        """
        Annonces publiées, les plus récentes d'abord, images préchargées.

        Returns:
            QuerySet[Property]: queryset des annonces publiées.
        """
        return Property.objects.published().with_images()


class PropertyListView(ListView):
    """
    Liste des annonces avec filtres, recherche et tri.
    """

    model = Property
    template_name = "properties/property_list.html"
    context_object_name = "properties"
    paginate_by = 9

    def get_queryset(self) -> QuerySet[Property]:
        """
        Applique les filtres (city, transaction, type, max_price, q),
        puis le tri (price_asc, price_desc, newest).

        Returns:
            QuerySet[Property]: queryset filtré et trié.
        """
        qs: QuerySet[Property] = Property.objects.published().with_owner_and_images()
        filters = PropertyFilterForm(self.request.GET).valid_filters()

        if "city" in filters:
            qs = qs.by_city(filters["city"])
        if "transaction_type" in filters:
            qs = qs.by_transaction(filters["transaction_type"])
        if "property_type" in filters:
            qs = qs.by_property_type(filters["property_type"])
        if "max_price" in filters:
            qs = qs.by_max_price(filters["max_price"])
        if "q" in filters:
            qs = qs.search(filters["q"])

        ordering = {"price_asc": "price", "price_desc": "-price"}
        return qs.order_by(ordering.get(filters.get("sort"), "-created_at"))


class PropertyDetailView(DetailView):
    """
    Fiche détail d'une annonce + formulaire de contact.
    """

    model = Property
    template_name = "properties/property_detail.html"
    context_object_name = "property"

    def get_queryset(self) -> QuerySet[Property]:
        """
        Annonces publiées, plus les brouillons du propriétaire connecté.

        Returns:
            QuerySet[Property]: queryset des annonces consultables.
        """
        return Property.objects.visible_to(self.request.user).with_owner_and_images()

    def get_context_data(self, **kwargs: object) -> dict:
        """
        Ajoute le formulaire de contact et l'état favori au contexte.

        Returns:
            dict: contexte de la vue.
        """
        ctx = super().get_context_data(**kwargs)  # type: ignore[arg-type]
        ctx["contact_form"] = ContactForm()
        ctx["is_favorite"] = (
            self.request.user.is_authenticated
            and self.object.favorites.filter(user=self.request.user).exists()
        )
        return ctx

    def post(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """
        Enregistre une demande de contact envoyée depuis la fiche annonce.

        Returns:
            HttpResponse: redirection (succès) ou formulaire réaffiché (erreur).
        """
        self.object = self.get_object()
        form = ContactForm(request.POST)
        if form.is_valid():
            contact: Contact = create_contact_request(self.object, form)
            send_contact_email(contact)
            messages.success(request, "Votre message a bien été envoyé !")
            return redirect(self.object.get_absolute_url())
        ctx = self.get_context_data()
        ctx["contact_form"] = form
        return self.render_to_response(ctx)


class PropertyImageFormSetMixin:
    """
    Valide ensemble l'annonce et ses photos (création et modification).

    Les vues filles définissent ``get_edited_object`` et ``save``.
    """

    object: Property | None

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

    def get_edited_object(self) -> Property | None:
        """Annonce modifiée, ou None lors d'une création."""
        raise NotImplementedError

    def save(self, form: PropertyForm, formset: forms.BaseInlineFormSet) -> Property:
        """Enregistre l'annonce et ses photos."""
        raise NotImplementedError

    def post(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """Enregistre si les deux formulaires sont valides, sinon les réaffiche."""
        self.object = self.get_edited_object()
        form = self.get_form()
        formset = self.get_image_formset()
        # Les deux validations sont évaluées pour afficher toutes les erreurs.
        if all([form.is_valid(), formset.is_valid()]):
            return redirect(self.save(form, formset).get_absolute_url())
        return self.render_to_response(self.get_context_data(form=form, image_formset=formset))


class PropertyCreateView(LoginRequiredMixin, PropertyImageFormSetMixin, CreateView):
    """
    Création d'une annonce (réservée aux utilisateurs connectés).
    """

    model = Property
    form_class = PropertyForm
    template_name = "properties/property_form.html"

    def get_edited_object(self) -> None:
        """Une création ne part d'aucune annonce existante."""
        return None

    def save(self, form: PropertyForm, formset: forms.BaseInlineFormSet) -> Property:
        """Crée l'annonce et ses photos pour l'utilisateur connecté."""
        property_ = create_property_with_images(self.request.user, form, formset)
        messages.success(
            self.request,
            (
                "Annonce publiée avec succès !"
                if property_.is_published
                else "Brouillon enregistré. Vous seul pouvez le consulter."
            ),
        )
        return property_


class PropertyUpdateView(
    LoginRequiredMixin, UserPassesTestMixin, PropertyImageFormSetMixin, UpdateView
):
    """
    Modification d'une annonce et de ses photos (réservée au propriétaire).
    """

    model = Property
    form_class = PropertyForm
    template_name = "properties/property_form.html"

    def get_queryset(self) -> QuerySet[Property]:
        """
        Charge l'annonce avec son propriétaire (vérification de permission).

        Returns:
            QuerySet[Property]: queryset préchargé.
        """
        return Property.objects.with_owner()

    def test_func(self) -> bool:
        """
        L'utilisateur doit être le propriétaire de l'annonce.

        Returns:
            bool: True si autorisé.
        """
        return self.get_object().owner == self.request.user

    def get_edited_object(self) -> Property:
        """Annonce désignée par l'URL."""
        return self.get_object()

    def save(self, form: PropertyForm, formset: forms.BaseInlineFormSet) -> Property:
        """Enregistre les modifications de l'annonce et de ses photos."""
        property_ = update_property_with_images(form, formset)
        messages.success(self.request, "Annonce mise à jour.")
        return property_


class PropertyDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """
    Suppression d'une annonce (réservée au propriétaire).
    """

    model = Property
    template_name = "properties/property_confirm_delete.html"
    success_url = reverse_lazy("properties:list")

    def get_queryset(self) -> QuerySet[Property]:
        """
        Charge l'annonce avec son propriétaire (vérification de permission).

        Returns:
            QuerySet[Property]: queryset préchargé.
        """
        return Property.objects.with_owner()

    def test_func(self) -> bool:
        """
        L'utilisateur doit être le propriétaire de l'annonce.

        Returns:
            bool: True si autorisé.
        """
        return self.get_object().owner == self.request.user


class PropertyFavoriteToggleView(LoginRequiredMixin, View):
    """
    Ajoute ou retire une annonce des favoris de l'utilisateur connecté.
    """

    def post(
        self,
        request: HttpRequest,
        pk: int,
        *args: object,
        **kwargs: object,
    ) -> HttpResponseRedirect:
        """
        Bascule l'état favori d'une annonce consultable par l'utilisateur.

        Returns:
            HttpResponseRedirect: page d'origine (``next``) ou fiche de l'annonce.
        """
        property_: Property = get_object_or_404(Property.objects.visible_to(request.user), pk=pk)
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            property=property_,
        )
        if not created:
            favorite.delete()
        next_url: str = request.POST.get("next", "")
        # Refuse une URL externe : évite une redirection ouverte.
        if url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return redirect(next_url)
        return redirect(property_)


class PropertyFavoritesListView(LoginRequiredMixin, ListView):
    """
    Liste des annonces favorisées par l'utilisateur connecté.
    """

    model = Favorite
    template_name = "properties/favorites.html"
    context_object_name = "favorites"
    paginate_by = 12

    def get_queryset(self) -> QuerySet[Favorite]:
        """
        Favoris encore consultables, avec annonce et images préchargées.

        Une annonce dépubliée disparaît de la liste sans perdre le favori.

        Returns:
            QuerySet[Favorite]: favoris triés par date décroissante.
        """
        return (
            Favorite.objects.filter(
                user=self.request.user,
                property__in=Property.objects.visible_to(self.request.user),
            )
            .select_related("property__owner")
            .prefetch_related("property__images")
            .order_by("-created_at")
        )
