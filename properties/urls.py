from django.urls import path

from . import views

app_name = "properties"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("annonces/", views.PropertyListView.as_view(), name="list"),
    path("annonces/favoris/", views.PropertyFavoritesListView.as_view(), name="favorites"),
    path("annonces/nouvelle/", views.PropertyCreateView.as_view(), name="create"),
    path("annonces/<int:pk>/", views.PropertyDetailView.as_view(), name="detail"),
    path(
        "annonces/<int:pk>/favorir/",
        views.PropertyFavoriteToggleView.as_view(),
        name="favorite_toggle",
    ),
    path("annonces/<int:pk>/modifier/", views.PropertyUpdateView.as_view(), name="update"),
    path("annonces/<int:pk>/supprimer/", views.PropertyDeleteView.as_view(), name="delete"),
]
