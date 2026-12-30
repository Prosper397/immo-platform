from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse

from properties.images import property_image_path, validate_property_image
from properties.managers import PropertyQuerySet


class Property(models.Model):
    """Annonce de location ou de vente, rattachée à son propriétaire."""

    TRANSACTION_CHOICES = [
        ("location", "Location"),
        ("vente", "Vente"),
    ]
    TYPE_CHOICES = [
        ("appartement", "Appartement"),
        ("studio", "Studio"),
        ("villa", "Villa"),
        ("maison", "Maison"),
        ("terrain", "Terrain"),
    ]

    objects = PropertyQuerySet.as_manager()

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="properties")
    title = models.CharField(max_length=200)
    description = models.TextField()
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_CHOICES)
    property_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    surface = models.PositiveIntegerField(help_text="Superficie en m²")
    rooms = models.PositiveIntegerField(default=1)
    bedrooms = models.PositiveIntegerField(default=1)
    bathrooms = models.PositiveIntegerField(default=1)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Annonce"
        verbose_name_plural = "Annonces"

    def __str__(self) -> str:
        return f"{self.title} - {self.city} ({self.get_transaction_type_display()})"

    def get_absolute_url(self) -> str:
        return reverse("properties:detail", kwargs={"pk": self.pk})

    @property
    def main_image(self) -> str | None:
        """URL de la photo principale ; exploite les photos préchargées."""
        first = self.images.first()
        return first.image.url if first else None


class PropertyImage(models.Model):
    """Photo d'une annonce ; la photo principale illustre les listes."""

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="images")
    # Validateur au niveau du modèle : il protège aussi l'administration.
    image = models.ImageField(upload_to=property_image_path, validators=[validate_property_image])
    is_main = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_main", "created_at", "pk"]
        verbose_name = "Photo"
        verbose_name_plural = "Photos"

    def __str__(self) -> str:
        return f"Photo de {self.property.title}"


class Favorite(models.Model):
    """
    Favori : un utilisateur sauvegarde une annonce.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="favorites")
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="favorites")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Favori"
        verbose_name_plural = "Favoris"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "property"],
                name="unique_favorite_per_user_property",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user.username} — {self.property.title}"


class Contact(models.Model):
    """Demande envoyée par un visiteur au propriétaire d'une annonce."""

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="inquiries")
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Demande de contact"
        verbose_name_plural = "Demandes de contact"

    def __str__(self) -> str:
        return f"{self.name} - {self.property.title}"
