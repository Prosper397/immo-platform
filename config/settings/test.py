"""
Réglages de test — Immo Platform.

Objectifs :

- **isolation** : aucun test n'écrit dans le vrai dossier ``media/`` ;
- **rapidité** : hachage de mot de passe rapide (MD5), car le coût volontaire
  de PBKDF2 n'apporte rien sur des comptes jetables ;
- **fidélité** : ``DEBUG=False``, comme en production.

``pytest`` ajoute par-dessus un dossier média unique par test (``conftest.py``).
Le dossier défini ici protège aussi ``manage.py test``, qui ignore conftest.
"""

import tempfile
from pathlib import Path

from .dev import *  # noqa: F403

DEBUG = False

# Barre de debug et hot reload n'ont aucun rôle pendant les tests.
_DEV_ONLY = ("debug_toolbar", "django_browser_reload")
INSTALLED_APPS = [app for app in INSTALLED_APPS if not app.startswith(_DEV_ONLY)]  # noqa: F405
MIDDLEWARE = [item for item in MIDDLEWARE if not item.startswith(_DEV_ONLY)]  # noqa: F405

MEDIA_ROOT = Path(tempfile.gettempdir()) / "immo-platform-tests" / "media"

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
