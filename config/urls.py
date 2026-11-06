"""
Routage principal — Immo Platform
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from config.health import health_check

# Personnalisation de l'admin
admin.site.site_header = "Immo Platform — Administration"
admin.site.site_title = "Immo Platform Admin"
admin.site.index_title = "Tableau de bord"

urlpatterns = [
    # Supervision
    path("health/", health_check, name="health"),
    # Admin
    path("admin/", admin.site.urls),
    # Apps locales
    path("", include("properties.urls")),
    path("compte/", include("accounts.urls")),
    path("contacts/", include("contacts.urls")),
]

# ==========================================================
# MODE DÉVELOPPEMENT
# ==========================================================
if settings.DEBUG:
    # Fichiers media & static
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

    # Hot reload Django
    urlpatterns += [
        path("__reload__/", include("django_browser_reload.urls")),
    ]

    # Django Debug Toolbar
    import debug_toolbar

    urlpatterns += [
        path("__debug__/", include(debug_toolbar.urls)),
    ]
