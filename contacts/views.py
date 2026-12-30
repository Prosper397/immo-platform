"""
Vues de l'application contacts — messagerie du propriétaire.
"""

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import DeleteView, DetailView, ListView

from contacts.selectors import contacts_with_property, inbox, inbox_counts
from contacts.services import set_read_state
from properties.models import Contact
from properties.permissions import OwnerRequiredMixin


class ContactListView(LoginRequiredMixin, ListView):
    """Boîte de réception des demandes reçues par le propriétaire."""

    template_name = "contacts/contact_list.html"
    context_object_name = "contacts"
    paginate_by = 20

    def get_queryset(self) -> QuerySet[Contact]:
        """Demandes reçues, selon l'onglet et la recherche courants."""
        return inbox(
            self.request.user,
            state=self.request.GET.get("filter", ""),
            query=self.request.GET.get("q", ""),
        )

    def get_context_data(self, **kwargs: object) -> dict:
        """Ajoute les compteurs et les critères courants."""
        ctx = super().get_context_data(**kwargs)
        counts = inbox_counts(self.request.user)
        ctx["total_count"] = counts.total
        ctx["unread_count"] = counts.unread
        ctx["read_count"] = counts.read
        ctx["current_filter"] = self.request.GET.get("filter", "")
        ctx["current_q"] = self.request.GET.get("q", "")
        return ctx


class ContactDetailView(OwnerRequiredMixin, DetailView):
    """Détail d'une demande, marquée comme lue à la consultation."""

    template_name = "contacts/contact_detail.html"
    context_object_name = "contact"
    owner_id_path = "property.owner_id"

    def get_queryset(self) -> QuerySet[Contact]:
        """Demandes avec leur annonce."""
        return contacts_with_property()

    def get(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """Affiche la demande et la marque comme lue."""
        response = super().get(request, *args, **kwargs)
        set_read_state(self.object, is_read=True)
        return response


@require_POST
@login_required
def mark_as_read(request: HttpRequest, pk: int) -> HttpResponseRedirect:
    """Marque une demande reçue comme lue."""
    contact: Contact = get_object_or_404(Contact, pk=pk, property__owner=request.user)
    set_read_state(contact, is_read=True)
    messages.success(request, "Message marqué comme lu.")
    return redirect("contacts:list")


@require_POST
@login_required
def mark_as_unread(request: HttpRequest, pk: int) -> HttpResponseRedirect:
    """Marque une demande reçue comme non lue."""
    contact: Contact = get_object_or_404(Contact, pk=pk, property__owner=request.user)
    set_read_state(contact, is_read=False)
    messages.info(request, "Message marqué comme non lu.")
    return redirect("contacts:list")


class ContactDeleteView(OwnerRequiredMixin, DeleteView):
    """Suppression d'une demande (propriétaire de l'annonce uniquement)."""

    template_name = "contacts/contact_confirm_delete.html"
    success_url = reverse_lazy("contacts:list")
    owner_id_path = "property.owner_id"

    def get_queryset(self) -> QuerySet[Contact]:
        """Demandes avec leur annonce."""
        return contacts_with_property()

    def form_valid(self, form: forms.Form) -> HttpResponseRedirect:
        """Supprime la demande et confirme."""
        messages.success(self.request, "Message supprimé.")
        return super().form_valid(form)
