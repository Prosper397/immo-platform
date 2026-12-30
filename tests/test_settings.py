"""
Garde-fous de configuration : clé secrète de production et isolation des médias.
"""

import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase


class ProductionSecretKeyTests(SimpleTestCase):
    """``config.settings.prod`` refuse de démarrer sans vraie clé."""

    def import_prod(self, secret_key: str) -> subprocess.CompletedProcess:
        """Importe les réglages de production dans un processus neuf."""
        env = {
            **os.environ,
            "SECRET_KEY": secret_key,
            "DATABASE_URL": "postgres://u:p@127.0.0.1:5432/db",
            "SENTRY_DSN": "",
            "PYTHONIOENCODING": "utf-8",
        }
        return subprocess.run(
            [sys.executable, "-c", "import config.settings.prod"],
            cwd=settings.BASE_DIR,
            env=env,
            capture_output=True,
            encoding="utf-8",
        )

    def test_missing_short_or_public_key_is_refused(self) -> None:
        for key in ("", "trop-courte", "django-insecure-" + "x" * 60):
            with self.subTest(key=key):
                result = self.import_prod(key)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("SECRET_KEY est obligatoire", result.stderr)

    def test_strong_key_is_accepted(self) -> None:
        result = self.import_prod("k3y" * 20)
        self.assertEqual(result.returncode, 0, result.stderr)


class MediaIsolationTests(SimpleTestCase):
    """Aucun test ne doit écrire dans le dossier média du projet."""

    def test_media_root_is_outside_the_project(self) -> None:
        self.assertNotIn(settings.BASE_DIR, settings.MEDIA_ROOT.parents)
