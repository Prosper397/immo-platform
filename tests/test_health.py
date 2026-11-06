"""
Tests du healthcheck — Immo Platform.
"""

from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse


class HealthCheckTests(TestCase):
    """GET /health/ — supervision base de données + cache."""

    def test_health_returns_200_when_everything_is_ok(self) -> None:
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["checks"]["database"], "ok")
        self.assertEqual(payload["checks"]["cache"], "ok")

    def test_health_returns_503_when_database_is_down(self) -> None:
        with patch("config.health.connection.cursor", side_effect=Exception("db down")):
            response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 503)
        payload = response.json()
        self.assertEqual(payload["status"], "error")
        self.assertEqual(payload["checks"]["database"], "error")
        self.assertEqual(payload["checks"]["cache"], "ok")

    def test_health_rejects_post(self) -> None:
        response = self.client.post(reverse("health"))
        self.assertEqual(response.status_code, 405)
