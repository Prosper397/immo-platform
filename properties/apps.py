from django.apps import AppConfig


class PropertiesConfig(AppConfig):
    name = "properties"

    def ready(self) -> None:
        """Enregistre les signaux au démarrage."""
        from properties import signals  # noqa: F401
