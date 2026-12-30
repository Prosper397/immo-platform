"""
Réglages de production — Immo Platform.

- DEBUG désactivé.
- PostgreSQL obligatoire via ``DATABASE_URL``.
- Email SMTP.
- WhiteNoise + stockage statique compressé et versionné.
- Sentry activé uniquement si ``SENTRY_DSN`` est fourni.
- Logs applicatifs rotatifs dans ``logs/errors.log``.
"""

import dj_database_url
import sentry_sdk
from decouple import Csv, config
from django.core.exceptions import ImproperlyConfigured
from sentry_sdk.integrations.django import DjangoIntegration

from .base import *  # noqa: F403

DEBUG = False

# ==========================================================
# CLÉ SECRÈTE
# ==========================================================
# Elle signe les sessions et les jetons : une clé absente, courte ou publiée
# dans le dépôt permettrait d'usurper n'importe quel compte.
SECRET_KEY_MIN_LENGTH = 50
if len(SECRET_KEY) < SECRET_KEY_MIN_LENGTH or SECRET_KEY.startswith(
    "django-insecure"
):  # noqa: F405
    raise ImproperlyConfigured(
        "SECRET_KEY est obligatoire en production : au moins 50 caractères "
        "aléatoires (voir deploy/README.md)."
    )

# ==========================================================
# HÔTES & CSRF
# ==========================================================
ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    default="localhost,127.0.0.1",
    cast=Csv(),
)
CSRF_TRUSTED_ORIGINS = config(
    "CSRF_TRUSTED_ORIGINS",
    default="",
    cast=Csv(),
)

# ==========================================================
# BASE DE DONNÉES — PostgreSQL via DATABASE_URL
# ==========================================================
DATABASE_URL = config("DATABASE_URL", default="")
if not DATABASE_URL:
    raise ImproperlyConfigured(
        "DATABASE_URL est obligatoire en production "
        "(ex. postgres://immo:motdepasse@127.0.0.1:5432/immo)."
    )

DATABASES = {
    "default": dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=config("DB_CONN_MAX_AGE", default=600, cast=int),
        conn_health_checks=True,
    )
}

# ==========================================================
# WHITENOISE — FICHIERS STATIQUES
# ==========================================================
# Doit être placé immédiatement après SecurityMiddleware.
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")  # noqa: F405

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# ==========================================================
# EMAIL SMTP
# ==========================================================
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": config("EMAIL_HOST", default="localhost"),
            "port": config("EMAIL_PORT", default=587, cast=int),
            "username": config("EMAIL_HOST_USER", default=""),
            "password": config("EMAIL_HOST_PASSWORD", default=""),
            "use_tls": config("EMAIL_USE_TLS", default=True, cast=bool),
            "timeout": config("EMAIL_TIMEOUT", default=10, cast=int),
        },
    }
}

ADMINS = [("Admin", config("ADMIN_EMAIL", default="admin@localhost"))]

# ==========================================================
# SÉCURITÉ PRODUCTION
# ==========================================================
# Configurable pour les tests locaux derrière un proxy HTTP.
SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=True, cast=bool)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = config("SECURE_HSTS_SECONDS", default=31536000, cast=int)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_REFERRER_POLICY = "same-origin"

# ==========================================================
# LOGGING — CONSOLE + FICHIER ROTATIF
# ==========================================================
LOG_DIR = BASE_DIR / "logs"  # noqa: F405
LOG_DIR.mkdir(parents=True, exist_ok=True)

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
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(LOG_DIR / "errors.log"),
            "maxBytes": 10 * 1024 * 1024,
            "backupCount": 5,
            "formatter": "verbose",
            "level": "ERROR",
        },
        "mail_admins": {
            "class": "django.utils.log.AdminEmailHandler",
            "level": "ERROR",
        },
    },
    "loggers": {
        "django.request": {
            "handlers": ["console", "file", "mail_admins"],
            "level": "ERROR",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console", "file"],
            "level": "WARNING",
            "propagate": False,
        },
        "django": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

# ==========================================================
# SENTRY (optionnel)
# ==========================================================
SENTRY_DSN = config("SENTRY_DSN", default="")
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[DjangoIntegration()],
        environment=config("SENTRY_ENVIRONMENT", default="production"),
        release=config("SENTRY_RELEASE", default="immo-platform@0.1.0"),
        traces_sample_rate=config("SENTRY_TRACES_SAMPLE_RATE", default=0.0, cast=float),
        send_default_pii=False,
    )
