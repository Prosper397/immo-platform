from django.contrib import admin

from properties.models import Contact


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "property", "created_at", "is_read")
    list_filter = ("is_read", "created_at")
    search_fields = ("name", "email", "message", "property__title")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
    list_per_page = 30

    actions = ["mark_as_read_action", "mark_as_unread_action"]

    @admin.action(description="Marquer comme lus")
    def mark_as_read_action(self, request, queryset):
        n = queryset.update(is_read=True)
        self.message_user(request, f"{n} message(s) marqué(s) comme lu(s).")

    @admin.action(description="Marquer comme non lus")
    def mark_as_unread_action(self, request, queryset):
        n = queryset.update(is_read=False)
        self.message_user(request, f"{n} message(s) marqué(s) comme non lu(s).")
