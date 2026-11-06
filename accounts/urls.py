from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    # Authentification
    path("inscription/", views.RegisterView.as_view(), name="register"),
    path("connexion/", views.CustomLoginView.as_view(), name="login"),
    path("deconnexion/", views.CustomLogoutView.as_view(), name="logout"),
    # Profil
    path("profil/", views.ProfileView.as_view(), name="profile"),
    path("profil/modifier/", views.ProfileUpdateView.as_view(), name="profile_edit"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    # Mot de passe
    path("mot-de-passe/", views.CustomPasswordChangeView.as_view(), name="password_change"),
    path(
        "mot-de-passe/confirme/",
        views.CustomPasswordChangeDoneView.as_view(),
        name="password_change_done",
    ),
]
