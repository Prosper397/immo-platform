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
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
    View,
)

from .forms import ContactForm, PropertyForm, PropertyImageFormSet
from .models import Contact, Favorite, Property
from .services import (
    create_contact_request,
    create_property_with_images,
    send_contact_email,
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
        city: str | None = self.request.GET.get("city")
        ttype: str | None = self.request.GET.get("transaction_type")
        ptype: str | None = self.request.GET.get("property_type")
        max_price: str | None = self.request.GET.get("max_price")
        q: str | None = self.request.GET.get("q")

        if city:
            qs = qs.by_city(city)
        if ttype:
            qs = qs.by_transaction(ttype)
        if ptype:
            qs = qs.by_property_type(ptype)
        if max_price:
            qs = qs.by_max_price(max_price)
        if q:
            qs = qs.search(q)

        sort: str | None = self.request.GET.get("sort")
        if sort == "price_asc":
            qs = qs.order_by("price")
        elif sort == "price_desc":
            qs = qs.order_by("-price")
        else:
            qs = qs.order_by("-created_at")
        return qs


class PropertyDetailView(DetailView):
    """
    Fiche détail d'une annonce + formulaire de contact.
    """

    model = Property
    template_name = "properties/property_detail.html"
    context_object_name = "property"

    def get_queryset(self) -> QuerySet[Property]:
        """
        Annonces publiées avec propriétaire et images préchargés.

        Returns:
            QuerySet[Property]: queryset des annonces publiées.
        """
        return Property.objects.published().with_owner_and_images()

    def get_context_data(self, **kwargs: object) -> dict:
        """
        Ajoute le formulaire de contact au contexte.

        Returns:
            dict: contexte de la vue.
        """
        ctx = super().get_context_data(**kwargs)  # type: ignore[arg-type]
        ctx["contact_form"] = ContactForm()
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


class PropertyCreateView(LoginRequiredMixin, CreateView):
    """
    Création d'une annonce (réservée aux utilisateurs connectés).
    """

    model = Property
    form_class = PropertyForm
    template_name = "properties/property_form.html"

    def get_image_formset(self) -> forms.BaseInlineFormSet:
        """
        Construit le formset inline d'images lié à la requête courante.

        Returns:
            BaseInlineFormSet: formset des images de l'annonce.
        """
        return PropertyImageFormSet(
            self.request.POST or None,
            self.request.FILES or None,
        )

    def get_context_data(self, **kwargs: object) -> dict:
        """
        Ajoute le formset d'images au contexte du formulaire.

        Returns:
            dict: contexte enrichi de la vue.
        """
        ctx = super().get_context_data(**kwargs)  # type: ignore[arg-type]
        ctx.setdefault("image_formset", self.get_image_formset())
        return ctx

    def post(
        self,
        request: HttpRequest,
        *args: object,
        **kwargs: object,
    ) -> HttpResponse:
        """
        Valide le formulaire d'annonce et le formset d'images ensemble.

        Returns:
            HttpResponse: redirection (succès) ou formulaire réaffiché (erreur).
        """
        self.object = None
        form = self.get_form()
        formset = self.get_image_formset()
        if form.is_valid() and formset.is_valid():
            return self.form_valid(form, formset)
        return self.form_invalid(form)

    def form_valid(
        self,
        form: PropertyForm,
        formset: forms.BaseInlineFormSet | None = None,
    ) -> HttpResponseRedirect:
        """
        Crée l'annonce puis ses images uploadées.

        Returns:
            HttpResponseRedirect: redirection vers la fiche de l'annonce.
        """
        property_: Property = create_property_with_images(self.request.user, form, formset)
        messages.success(self.request, "Annonce publiée avec succès !")
        return redirect(property_.get_absolute_url())


class PropertyUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """
    Modification d'une annonce (réservée au propriétaire).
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
        Bascule l'état favori de l'annonce.

        Returns:
            HttpResponseRedirect: redirection vers la fiche de l'annonce.
        """
        property_: Property = get_object_or_404(Property, pk=pk)
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            property=property_,
        )
        if not created:
            favorite.delete()
        return redirect("properties:detail", pk=pk)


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
        Favoris de l'utilisateur, avec annonce et images préchargées.

        Returns:
            QuerySet[Favorite]: favoris triés par date décroissante.
        """
        return (
            Favorite.objects.filter(user=self.request.user)
            .select_related("property__owner")
            .prefetch_related("property__images")
            .order_by("-created_at")
        )
