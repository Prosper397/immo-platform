"""
Healthcheck — Immo Platform.

Endpoint public, sans authentification, utilisé par Nginx, systemd, les
sondes de supervision et les plateformes de déploiement.

Vérifie :
- la connexion à la base de données (SELECT 1) ;
- le cache (écriture puis lecture d'une clé éphémère).

Retourne 200 si tout va bien, 503 sinon. Aucun détail sensible n'est exposé.
"""

from django.core.cache import cache
from django.db import connection
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET


@csrf_exempt
@require_GET
def health_check(request: HttpRequest) -> JsonResponse:
    """Vérifie la base de données et le cache, puis renvoie un statut JSON."""
    checks: dict[str, str] = {}
    status = 200

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "error"
        status = 503

    try:
        cache.set("health_check", "ok", timeout=5)
        if cache.get("health_check") != "ok":
            raise RuntimeError("cache read/write failed")
        checks["cache"] = "ok"
    except Exception:
        checks["cache"] = "error"
        status = 503

    return JsonResponse(
        {"status": "ok" if status == 200 else "error", "checks": checks},
        status=status,
    )
