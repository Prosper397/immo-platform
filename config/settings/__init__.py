"""
Réglages Django — Immo Platform.

Le package est découpé par environnement :

- ``config.settings.base`` : réglages communs (ne pas utiliser directement).
- ``config.settings.dev``  : développement local (DEBUG, SQLite, console email).
- ``config.settings.prod`` : production (PostgreSQL, SMTP, WhiteNoise, Sentry).

Le module actif est choisi via ``DJANGO_SETTINGS_MODULE``.
"""
