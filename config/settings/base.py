"""
Réglages communs — Immo Platform.

Ce module ne doit pas être utilisé directement : choisir ``config.settings.dev``
ou ``config.settings.prod`` via ``DJANGO_SETTINGS_MODULE``.
"""

from pathlib import Path

from decouple import Csv, config

# ==========================================================
# CHEMINS DE BASE
# ==========================================================
# base.py → settings/ → config/ → racine du projet
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ==========================================================
# SÉCURITÉ
# ==========================================================
# Aucune valeur par défaut ici : dev.py fournit une clé jetable, prod.py exige
# une vraie clé et refuse de démarrer sinon.
SECRET_KEY = config("SECRET_KEY", default="")
DEBUG = False
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="127.0.0.1,localhost", cast=Csv())

# Origines de confiance pour le développement (CSRF)
CSRF_TRUSTED_ORIGINS = config(
    "CSRF_TRUSTED_ORIGINS",
    default=(
        "http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:8010,http://localhost:8010"
    ),
    cast=Csv(),
)

# Cookies & en-têtes de sécurité (appliqués en dev comme en prod)
SESSION_COOKIE_HTTPONLY = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# ==========================================================
# APPLICATIONS
# ==========================================================
INSTALLED_APPS = [
    # Django built-in
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # Tailwind CSS v4 + daisyUI
    "tailwind",
    "theme",
    # Apps locales
    "properties",
    "accounts",
    "contacts",
]

# ==========================================================
# MIDDLEWARE
# ==========================================================
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.common.BrokenLinkEmailsMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# ==========================================================
# URLS & WSGI
# ==========================================================
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# ==========================================================
# TEMPLATES
# ==========================================================
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.media",
                "django.template.context_processors.static",
                "properties.context_processors.unread_messages",
            ],
        },
    },
]

# ==========================================================
# VALIDATION DES MOTS DE PASSE
# ==========================================================
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ==========================================================
# INTERNATIONALISATION
# ==========================================================
LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Lome"
USE_I18N = True
USE_TZ = True

LOCALE_PATHS = [BASE_DIR / "locale"]

# ==========================================================
# FICHIERS STATIQUES & MEDIA
# ==========================================================
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# ==========================================================
# DIVERS
# ==========================================================
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ==========================================================
# AUTHENTIFICATION
# ==========================================================
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "properties:home"
LOGOUT_REDIRECT_URL = "properties:home"

# ==========================================================
# EMAIL
# ==========================================================
# Console par défaut, SMTP en prod. MAILERS remplace les réglages EMAIL_*,
# dépréciés depuis Django 6.1.
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.console.EmailBackend"}}
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="noreply@immo-platform.local")

# ==========================================================
# LOGGING
# ==========================================================
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name} — {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
        "mail_admins": {
            "class": "django.utils.log.AdminEmailHandler",
            "level": "ERROR",
        },
    },
    "loggers": {
        "django.request": {
            "handlers": ["console", "mail_admins"],
            "level": "ERROR",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}

# ==========================================================
# UPLOAD
# ==========================================================
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# ==========================================================
# TAILWIND
# ==========================================================
TAILWIND_APP_NAME = "theme"
