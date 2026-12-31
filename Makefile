# Immo Platform — raccourcis de développement
#
# Sous Windows, utiliser plutôt les commandes PowerShell équivalentes
# (voir README.md) ou installer GNU Make.

PYTHON ?= python
SETTINGS_DEV := config.settings.dev
SETTINGS_PROD := config.settings.prod

.PHONY: help dev seed test lint format audit prod-check collectstatic migrate db-up db-down db-logs

help:
	@echo "Cibles disponibles :"
	@echo "  make dev           Lance le serveur de développement"
	@echo "  make seed          Crée les données de démonstration (dev)"
	@echo "  make test          Lance la suite de tests"
	@echo "  make lint          Vérifie ruff + black"
	@echo "  make format        Corrige ruff + formate avec black"
	@echo "  make audit         Audite les dépendances (pip-audit)"
	@echo "  make prod-check    Django check --deploy avec les settings prod"
	@echo "  make collectstatic Collecte les fichiers statiques (prod)"
	@echo "  make migrate       Applique les migrations (dev)"
	@echo "  make db-up         Démarre PostgreSQL + Redis (Docker)"
	@echo "  make db-down       Arrête PostgreSQL + Redis"
	@echo "  make db-logs       Affiche les logs PostgreSQL + Redis"

dev:
	$(PYTHON) manage.py runserver --settings=$(SETTINGS_DEV)

seed:
	$(PYTHON) manage.py seed_demo --settings=$(SETTINGS_DEV)

test:
	$(PYTHON) -m pytest -q

lint:
	ruff check .
	black --check .

format:
	ruff check . --fix
	black .

# Même exception que la CI (voir .github/workflows/ci.yml), à retirer avec elle.
audit:
	pip-audit -r requirements.txt --progress-spinner off --ignore-vuln CVE-2026-137940

prod-check:
	$(PYTHON) manage.py check --deploy --settings=$(SETTINGS_PROD)

collectstatic:
	$(PYTHON) manage.py collectstatic --noinput --settings=$(SETTINGS_PROD)

migrate:
	$(PYTHON) manage.py migrate --settings=$(SETTINGS_DEV)

db-up:
	docker compose -f docker-compose.dev.yml up -d

db-down:
	docker compose -f docker-compose.dev.yml down

db-logs:
	docker compose -f docker-compose.dev.yml logs -f
