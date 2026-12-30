"""
Réglages de développement — Immo Platform.

- DEBUG activé, erreurs détaillées.
- SQLite par défaut, PostgreSQL possible via ``DATABASE_URL``.
- Email affiché dans la console.
- Debug Toolbar et hot reload activés.
"""

import dj_database_url
from decouple import Csv, config

from .base import *  # noqa: F403

DEBUG = True

# Clé jetable : permet de démarrer sans .env, refusée par prod.py.
SECRET_KEY = SECRET_KEY or "django-insecure-cle-reservee-au-developpement-local"  # noqa: F405

ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    default="127.0.0.1,localhost,testserver",
    cast=Csv(),
)

# ==========================================================
# BASE DE DONNÉES
# ==========================================================
DATABASE_URL = config("DATABASE_URL", default="")
if DATABASE_URL:
    # Permet de lancer les tests ou le serveur local sur PostgreSQL
    # (utilisé notamment par la CI).
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# ==========================================================
# EMAIL
# ==========================================================
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# ==========================================================
# OUTILS DE DÉVELOPPEMENT
# ==========================================================
INSTALLED_APPS = [
    *INSTALLED_APPS,  # noqa: F405
    "debug_toolbar",
    "django_browser_reload",
]

MIDDLEWARE = [
    "debug_toolbar.middleware.DebugToolbarMiddleware",
    *MIDDLEWARE,  # noqa: F405
    "django_browser_reload.middleware.BrowserReloadMiddleware",
]

INTERNAL_IPS = ["127.0.0.1"]

# Chemin npm sous Windows — surchargeable via NPM_BIN_PATH (ex. "npm" sous Linux).
NPM_BIN_PATH = config("NPM_BIN_PATH", default=r"C:\Program Files\nodejs\npm.cmd")
