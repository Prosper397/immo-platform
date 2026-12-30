"""
Vues de l'application contacts — Immo Platform
"""

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q, QuerySet
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import DeleteView, DetailView, ListView

from properties.models import Contact, Property
from properties.services import create_contact_request, send_contact_email

from .forms import ContactForm


def send_contact(request: HttpRequest, property_pk: int) -> HttpResponseRedirect:
    """
    Enregistre une demande de contact envoyée depuis une fiche annonce.

    Args:
        request: requête HTTP (POST attendu pour l'enregistrement).
        property_pk: identifiant de l'annonce concernée.

    Returns:
        HttpResponseRedirect: redirection vers la fiche de l'annonce.
    """
    prop: Property = get_object_or_404(Property, pk=property_pk, is_published=True)
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            contact: Contact = create_contact_request(prop, form)
            send_contact_email(contact)
            messages.success(request, "Votre message a bien été envoyé au propriétaire.")
        else:
            messages.error(request, "Erreur dans le formulaire.")
    return redirect(prop.get_absolute_url())


class ContactListView(LoginRequiredMixin, ListView):
    """
    Boîte de réception des demandes de contact reçues par le propriétaire.
    """

    model = Contact
    template_name = "contacts/contact_list.html"
    context_object_name = "contacts"
    paginate_by = 20

    def get_queryset(self) -> QuerySet[Contact]:
        """
        Demandes reçues par l'utilisateur connecté, avec filtre lu/non lu
        et recherche textuelle.

        Returns:
            QuerySet[Contact]: demandes filtrées et triées par date décroissante.
        """
        qs = (
            Contact.objects.filter(property__owner=self.request.user)
            .select_related("property")
            .order_by("-created_at")
        )
        filter_param: str | None = self.request.GET.get("filter")
        if filter_param == "unread":
            qs = qs.filter(is_read=False)
        elif filter_param == "read":
            qs = qs.filter(is_read=True)
        q: str | None = self.request.GET.get("q")
        if q:
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(email__icontains=q)
                | Q(message__icontains=q)
                | Q(property__title__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs: object) -> dict:
        """
        Ajoute les compteurs (total, lus, non lus) et les filtres courants.

        Returns:
            dict: contexte enrichi de la vue.
        """
        ctx = super().get_context_data(**kwargs)
        base = Contact.objects.filter(property__owner=self.request.user)
        ctx["total_count"] = base.count()
        ctx["unread_count"] = base.filter(is_read=False).count()
        ctx["read_count"] = base.filter(is_read=True).count()
        ctx["current_filter"] = self.request.GET.get("filter", "")
        ctx["current_q"] = self.request.GET.get("q", "")
        return ctx


class ContactDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    """
    Détail d'une demande de contact ; marquée comme lue à la consultation.
    """

    model = Contact
    template_name = "contacts/contact_detail.html"
    context_object_name = "contact"

    def get_queryset(self) -> QuerySet[Contact]:
        """
        Charge la demande avec son annonce et le propriétaire de celle-ci.

        Returns:
            QuerySet[Contact]: queryset préchargé (évite les N+1).
        """
        return Contact.objects.select_related("property__owner")

    def test_func(self) -> bool:
        """
        Seul le propriétaire de l'annonce peut consulter la demande.

        Returns:
            bool: True si autorisé.
        """
        return self.get_object().property.owner == self.request.user

    def get(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """
        Affiche la demande et la marque comme lue si nécessaire.

        Returns:
            HttpResponse: réponse de la vue détail.
        """
        response = super().get(request, *args, **kwargs)
        if not self.object.is_read:
            self.object.is_read = True
            self.object.save(update_fields=["is_read"])
        return response


@require_POST
@login_required
def mark_as_read(request: HttpRequest, pk: int) -> HttpResponseRedirect:
    """
    Marque une demande de contact comme lue.

    Args:
        request: requête HTTP.
        pk: identifiant de la demande.

    Returns:
        HttpResponseRedirect: redirection vers la boîte de réception.
    """
    contact: Contact = get_object_or_404(Contact, pk=pk, property__owner=request.user)
    contact.is_read = True
    contact.save(update_fields=["is_read"])
    messages.success(request, "Message marqué comme lu.")
    return redirect("contacts:list")


@require_POST
@login_required
def mark_as_unread(request: HttpRequest, pk: int) -> HttpResponseRedirect:
    """
    Marque une demande de contact comme non lue.

    Args:
        request: requête HTTP.
        pk: identifiant de la demande.

    Returns:
        HttpResponseRedirect: redirection vers la boîte de réception.
    """
    contact: Contact = get_object_or_404(Contact, pk=pk, property__owner=request.user)
    contact.is_read = False
    contact.save(update_fields=["is_read"])
    messages.info(request, "Message marqué comme non lu.")
    return redirect("contacts:list")


class ContactDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """
    Suppression d'une demande de contact (propriétaire de l'annonce uniquement).
    """

    model = Contact
    template_name = "contacts/contact_confirm_delete.html"
    success_url = reverse_lazy("contacts:list")

    def get_queryset(self) -> QuerySet[Contact]:
        """
        Charge la demande avec son annonce et le propriétaire de celle-ci.

        Returns:
            QuerySet[Contact]: queryset préchargé (évite les N+1).
        """
        return Contact.objects.select_related("property__owner")

    def test_func(self) -> bool:
        """
        Seul le propriétaire de l'annonce peut supprimer la demande.

        Returns:
            bool: True si autorisé.
        """
        return self.get_object().property.owner == self.request.user

    def form_valid(self, form: forms.Form) -> HttpResponseRedirect:
        """
        Ajoute un message de confirmation après la suppression.

        Returns:
            HttpResponseRedirect: redirection vers la boîte de réception.
        """
        messages.success(self.request, "Message supprimé.")
        return super().form_valid(form)
