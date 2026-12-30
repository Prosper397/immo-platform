"""
Configuration pytest partagée par toutes les apps.
"""

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolated_media_root(settings, tmp_path: Path) -> Path:
    """
    Redirige les uploads de chaque test vers un dossier temporaire unique.

    ``autouse`` : l'isolation ne dépend pas de la mémoire du développeur. La
    fixture ``settings`` équivaut à ``override_settings`` et restaure la valeur
    d'origine après chaque test.
    """
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT
