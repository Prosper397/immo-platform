"""
Tests de régression du design system CSS natif.

Ils portent sur les fichiers servis, pas sur le HTML des vues : les tests de
vues restent ainsi indépendants des classes CSS.
"""

import re
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.contrib.staticfiles.storage import staticfiles_storage
from django.core.management import call_command
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from properties.forms import PropertyFilterForm

LAYERS = ("tokens", "base", "components", "utilities")
APPS = ("accounts", "contacts", "properties")

# Classes composées par une variable dans un gabarit.
DYNAMIC_CLASSES = {"icon--arrow", "toast--success", "toast--error"}


def read_static(path: str) -> str:
    """Lit un fichier statique là où Django le trouve réellement."""
    found = finders.find(path)
    if not found:
        raise AssertionError(f"Fichier statique introuvable : {path}")
    return Path(found).read_text(encoding="utf-8")


def read_css() -> str:
    """Réunit les quatre couches, sans les commentaires."""
    css = "\n".join(read_static(f"css/{name}.css") for name in LAYERS)
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def template_files() -> list[Path]:
    """Liste les gabarits du projet, hors administration Django."""
    roots = [settings.BASE_DIR / "templates"]
    roots += [settings.BASE_DIR / app / "templates" for app in APPS]
    return [path for root in roots for path in root.rglob("*.html") if "admin" not in path.parts]


def classes_in_templates() -> set[str]:
    """Extrait les classes littérales, y compris dans les branches conditionnelles."""
    names: set[str] = set()
    for path in template_files():
        html = re.sub(r"\{%.*?%\}", " ", path.read_text(encoding="utf-8"), flags=re.S)
        for value in re.findall(r'\bclass="([^"]*)"', html):
            value = re.sub(r"\S*\{\{.*?\}\}\S*", " ", value)
            names.update(value.split())
    return names


def contrast(first: str, second: str) -> float:
    """Calcule le rapport de contraste WCAG entre deux couleurs hexadécimales."""

    def luminance(color: str) -> float:
        channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


class ServedCssTests(TestCase):
    """Le CSS doit arriver au navigateur sans aucune étape de compilation."""

    def test_home_links_the_single_entry_point(self) -> None:
        self.assertContains(self.client.get(reverse("properties:home")), "css/main.css")

    def test_entry_point_imports_the_four_layers_in_order(self) -> None:
        imports = re.findall(
            r'@import url\("(\w+)\.css"\) layer\((\w+)\)', read_static("css/main.css")
        )
        self.assertEqual(imports, [(name, name) for name in LAYERS])

    def test_key_classes_are_present(self) -> None:
        css = read_css()
        for name in ("btn", "card", "grid"):
            with self.subTest(name=name):
                self.assertRegex(css, rf"\.{name}\s*[,{{]")

    def test_every_class_used_is_styled(self) -> None:
        defined = set(re.findall(r"\.([a-zA-Z][\w-]*)", read_css()))
        self.assertEqual((classes_in_templates() | DYNAMIC_CLASSES) - defined, set())

    def test_every_icon_used_exists(self) -> None:
        available = set(re.findall(r'<symbol[^>]*\bid="([\w-]+)"', read_static("img/icons.svg")))
        used = {
            name
            for path in template_files()
            for name in re.findall(r'_icon\.html" with name="([\w-]+)"', path.read_text("utf-8"))
        }
        self.assertTrue(used)
        self.assertEqual(used - available, set())

    def test_production_storage_resolves_every_reference(self) -> None:
        """Une police, une image ou un @import manquant ferait échouer la collecte."""
        storages = {
            **settings.STORAGES,
            "staticfiles": {
                "BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"
            },
        }
        with (
            tempfile.TemporaryDirectory() as folder,
            override_settings(STATIC_ROOT=folder, STORAGES=storages),
        ):
            call_command("collectstatic", interactive=False, verbosity=0)
            entry = Path(folder) / staticfiles_storage.stored_name("css/main.css")
            for name in re.findall(r'url\("([^"]+)"\)', entry.read_text("utf-8")):
                self.assertRegex(name, r"\.[0-9a-f]{12}\.css$")
                self.assertTrue((entry.parent / name).is_file())


class NoNodeDependencyTests(SimpleTestCase):
    """Le front-end ne dépend ni de Node, ni d'un framework CSS, ni d'un tiers."""

    def test_no_node_project_remains(self) -> None:
        for name in ("package.json", "theme/static_src/package.json", "theme/apps.py"):
            with self.subTest(name=name):
                self.assertFalse((settings.BASE_DIR / name).exists())

    def test_no_tailwind_in_python_configuration(self) -> None:
        self.assertFalse([app for app in settings.INSTALLED_APPS if "tailwind" in app])
        requirements = (settings.BASE_DIR / "requirements.txt").read_text(encoding="utf-8")
        self.assertNotIn("tailwind", requirements.lower())

    def test_assets_are_served_locally(self) -> None:
        self.assertNotRegex(read_css(), r"url\([\"']?(https?:)?//")
        for path in template_files():
            with self.subTest(path=path.name):
                self.assertNotRegex(
                    path.read_text(encoding="utf-8"), r"<(link|script|img)[^>]+(https?:)?//"
                )


class ContrastTests(SimpleTestCase):
    """Couples texte / fond du design system, au niveau AA."""

    TEXT_PAIRS = (
        ("ink-900", "ivory-100"),
        ("ink-600", "ivory-50"),
        ("ink-600", "ivory-100"),
        ("ink-600", "ivory-200"),
        ("ivory-100", "green-800"),
        ("ivory-100", "green-700"),
        ("ivory-100", "green-900"),
        ("brass-300", "green-800"),
        ("brass-300", "green-900"),
        ("ivory-50", "terracotta-600"),
        ("terracotta-600", "ivory-50"),
        ("terracotta-600", "ivory-100"),
        ("terracotta-700", "terracotta-100"),
        ("green-800", "green-100"),
        ("brass-700", "brass-100"),
        ("red-700", "ivory-50"),
        ("red-700", "red-100"),
    )

    def setUp(self) -> None:
        self.colors = dict(
            re.findall(r"--([\w-]+):\s*(#[0-9a-f]{6});", read_static("css/tokens.css"))
        )

    def test_text_reaches_4_5(self) -> None:
        for text, background in self.TEXT_PAIRS:
            with self.subTest(text=text, background=background):
                ratio = contrast(self.colors[text], self.colors[background])
                self.assertGreaterEqual(ratio, 4.5)

    def test_field_borders_reach_3(self) -> None:
        border = self.colors["color-border-strong"]
        for background in ("ivory-50", "ivory-100"):
            with self.subTest(background=background):
                self.assertGreaterEqual(contrast(border, self.colors[background]), 3)


class ActiveFiltersTests(SimpleTestCase):
    """Pastilles « filtre actif » de la liste."""

    def test_only_valid_and_filled_criteria_are_listed(self) -> None:
        form = PropertyFilterForm({"city": "Lomé", "max_price": "abc", "sort": "price_asc"})
        form.is_valid()
        self.assertIn("Lomé", str(form.active_filters()))
        self.assertEqual(len(form.active_filters()), 1)


class ErrorPageTests(TestCase):
    """Les pages d'erreur utilisent le gabarit commun."""

    def test_404_is_rendered_in_french(self) -> None:
        response = self.client.get("/page-inexistante/")
        self.assertContains(response, "Revenir à l'accueil", status_code=404, html=False)

    def test_expired_form_gets_a_dedicated_page(self) -> None:
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse("accounts:login"), {"username": "ama"})
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403_csrf.html")
