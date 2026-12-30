from django.urls import path

from . import views

app_name = "contacts"

urlpatterns = [
    # Boîte de réception
    path("", views.ContactListView.as_view(), name="list"),
    # Détail
    path("<int:pk>/", views.ContactDetailView.as_view(), name="detail"),
    # Actions
    path("<int:pk>/lue/", views.mark_as_read, name="mark_read"),
    path("<int:pk>/non-lue/", views.mark_as_unread, name="mark_unread"),
    path("<int:pk>/supprimer/", views.ContactDeleteView.as_view(), name="delete"),
]
