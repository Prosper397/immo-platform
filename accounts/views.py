"""
Vues de l'application accounts — Immo Platform
Gestion de l'authentification et du profil utilisateur.
"""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordChangeDoneView,
    PasswordChangeView,
)
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from properties.models import Contact, Property

from .forms import ProfileUpdateForm, RegisterForm


class RegisterView(CreateView):
    """
    Création de compte utilisateur.

    Connecte automatiquement l'utilisateur après inscription.
    """

    form_class = RegisterForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("properties:home")

    def dispatch(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """
        Empêche un utilisateur déjà connecté de s'inscrire à nouveau.

        Returns:
            HttpResponse: redirection ou réponse standard de la vue.
        """
        if request.user.is_authenticated:
            return redirect("properties:home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form: RegisterForm) -> HttpResponseRedirect:
        """
        Crée le compte puis connecte automatiquement l'utilisateur.

        Returns:
            HttpResponseRedirect: redirection vers l'accueil.
        """
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(
            self.request,
            f"Bienvenue {self.object.username} ! Votre compte a été créé avec succès.",
        )
        return response

    def form_invalid(self, form: RegisterForm) -> HttpResponse:
        """
        Ajoute un message d'erreur et réaffiche le formulaire.

        Returns:
            HttpResponse: formulaire réaffiché avec les erreurs.
        """
        messages.error(
            self.request,
            "Erreur lors de l'inscription. Veuillez vérifier les informations saisies.",
        )
        return super().form_invalid(form)


class CustomLoginView(LoginView):
    """
    Connexion utilisateur avec message de bienvenue.

    Redirige vers `next` ou vers LOGIN_REDIRECT_URL.
    """

    template_name = "accounts/login.html"
    redirect_authenticated_user = True  # déjà connecté → redirection auto

    def form_valid(self, form: AuthenticationForm) -> HttpResponseRedirect:
        """
        Connecte l'utilisateur et affiche un message de bienvenue.

        Returns:
            HttpResponseRedirect: redirection post-connexion.
        """
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Content de vous revoir, {self.request.user.username} !",
        )
        return response

    def form_invalid(self, form: AuthenticationForm) -> HttpResponse:
        """
        Affiche un message d'erreur en cas d'identifiants invalides.

        Returns:
            HttpResponse: formulaire réaffiché avec les erreurs.
        """
        messages.error(
            self.request,
            "Identifiants invalides. Veuillez réessayer.",
        )
        return super().form_invalid(form)


class CustomLogoutView(LogoutView):
    """
    Déconnexion utilisateur.

    Django >= 5 : la déconnexion se fait uniquement via POST.
    """

    next_page = reverse_lazy("properties:home")

    def dispatch(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """
        Affiche un message de confirmation avant la déconnexion.

        Returns:
            HttpResponse: réponse standard de la vue de déconnexion.
        """
        if request.user.is_authenticated:
            messages.info(request, "Vous avez été déconnecté avec succès.")
        return super().dispatch(request, *args, **kwargs)


class ProfileView(LoginRequiredMixin, ListView):
    """
    Tableau de bord utilisateur.

    Affiche les annonces de l'utilisateur + statistiques.
    """

    model = Property
    template_name = "accounts/profile.html"
    context_object_name = "properties"
    paginate_by = 12

    def get_queryset(self) -> QuerySet[Property]:
        """
        Annonces de l'utilisateur connecté, images préchargées.

        Returns:
            QuerySet[Property]: annonces triées par date décroissante.
        """
        return Property.objects.by_owner(self.request.user).with_images().order_by("-created_at")

    def get_context_data(self, **kwargs: object) -> dict:
        """
        Ajoute les statistiques (publiées, brouillons, messages non lus).

        Returns:
            dict: contexte enrichi de la vue.
        """
        ctx = super().get_context_data(**kwargs)  # type: ignore[arg-type]
        qs = Property.objects.by_owner(self.request.user)

        ctx["published_count"] = qs.filter(is_published=True).count()
        ctx["draft_count"] = qs.filter(is_published=False).count()
        ctx["messages_count"] = Contact.objects.filter(
            property__owner=self.request.user,
            is_read=False,
        ).count()

        return ctx


class DashboardView(LoginRequiredMixin, TemplateView):
    """
    Tableau de bord de l'utilisateur connecté :
    statistiques + annonces + messages non lus.
    """

    template_name = "accounts/dashboard.html"

    def get_context_data(self, **kwargs: object) -> dict:
        """
        Prépare les annonces et compteurs du tableau de bord.

        Returns:
            dict: contexte enrichi de la vue.
        """
        ctx = super().get_context_data(**kwargs)  # type: ignore[arg-type]
        user = self.request.user
        properties_qs: QuerySet[Property] = (
            Property.objects.by_owner(user).with_images().order_by("-created_at")
        )
        ctx["properties"] = properties_qs
        ctx["published_count"] = properties_qs.filter(is_published=True).count()
        ctx["draft_count"] = properties_qs.filter(is_published=False).count()
        ctx["messages_count"] = Contact.objects.filter(
            property__owner=user,
            is_read=False,
        ).count()
        ctx["unread_messages_count"] = ctx["messages_count"]
        return ctx


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """
    Permet à l'utilisateur de modifier ses informations
    (email, prénom, nom).
    """

    model = User
    form_class = ProfileUpdateForm
    template_name = "accounts/profile_edit.html"
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset: QuerySet[User] | None = None) -> User:
        """
        Force l'objet modifié à être l'utilisateur connecté.

        Returns:
            User: utilisateur courant.
        """
        return self.request.user

    def form_valid(self, form: ProfileUpdateForm) -> HttpResponseRedirect:
        """
        Enregistre le profil et affiche un message de confirmation.

        Returns:
            HttpResponseRedirect: redirection vers le profil.
        """
        messages.success(self.request, "Votre profil a été mis à jour avec succès.")
        return super().form_valid(form)


class CustomPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    """
    Formulaire de changement de mot de passe.
    """

    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:password_change_done")

    def form_valid(self, form: PasswordChangeForm) -> HttpResponseRedirect:
        """
        Enregistre le nouveau mot de passe et affiche un message.

        Returns:
            HttpResponseRedirect: redirection vers la confirmation.
        """
        messages.success(self.request, "Votre mot de passe a été modifié avec succès.")
        return super().form_valid(form)


class CustomPasswordChangeDoneView(LoginRequiredMixin, PasswordChangeDoneView):
    """
    Page de confirmation après changement de mot de passe.
    """

    template_name = "accounts/password_change_done.html"
