from django.contrib import admin

from .models import Property, PropertyImage
from .services import save_property_images


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "city",
        "transaction_type",
        "property_type",
        "price",
        "owner",
        "is_published",
    )
    list_filter = ("transaction_type", "property_type", "is_published", "city")
    search_fields = ("title", "city", "address")
    inlines = [PropertyImageInline]

    def save_formset(self, request, form, formset, change) -> None:
        """Applique aux photos le même traitement que sur le site public."""
        if formset.model is PropertyImage:
            save_property_images(formset)
        else:
            super().save_formset(request, form, formset, change)
