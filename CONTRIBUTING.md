# Contribuer à Immo Platform

## Prérequis

- Python 3.12+
- Git

## Installation

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Le CSS est natif : modifier un fichier de `static/css/` suffit, sans compilation.
Une nouvelle couleur ou un nouvel espacement se déclare dans `tokens.css`, un
composant dans `components.css`.

## Environnement

- `config.settings.dev` : développement (SQLite, email console, debug toolbar).
- `config.settings.prod` : production (PostgreSQL, SMTP, WhiteNoise, Sentry).
- Le module actif est choisi par `DJANGO_SETTINGS_MODULE`.
- Ne jamais committer `.env` ; utiliser `.env.example` comme modèle.
- PostgreSQL local optionnel : `docker compose -f docker-compose.dev.yml up -d`
  puis `DATABASE_URL=postgres://immo:immo@127.0.0.1:5433/immo`.

## Branches

- `main` : branche stable, toujours verte.
- `feat/<nom>` : nouvelle fonctionnalité.
- `fix/<nom>` : correction de bug.
- `refactor/<nom>` : refactoring sans changement fonctionnel.
- `chore/<nom>` : outillage, dépendances, configuration.

## Messages de commit (Conventional Commits)

Format : `<type>(<scope>): <description>`

Types autorisés : `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `chore`, `style`.

Exemples :

```text
feat(favorites): add toggle and favorites list
refactor(views): add type hints and docstrings
perf(orm): add select_related/prefetch_related
test: add models/views/managers/forms tests (70 total)
chore: add pyproject, ruff, black, pinned requirements
```

Règles :

- Message à l'impératif, en anglais, sans point final.
- Un commit = un changement cohérent.
- Ne jamais committer `venv/`, `db.sqlite3` ou les fichiers media.

## Tests

```powershell
python manage.py test
```

- Les tests doivent être **verts avant tout commit**.
- Utiliser `unittest` (Django `TestCase`) ou `pytest-django`.
- Chaque bug corrigé doit être couvert par un test de régression.

## Qualité de code

```powershell
ruff check .
black --check .
black .
pip-audit -r requirements.txt
```

- `ruff check .` doit retourner **0 avertissement**.
- Le code est formaté avec `black` (line-length 100).
- Les migrations sont exclues du lint/format.
- `pip-audit` doit être lancé avant une mise en production.

Avec GNU Make : `make lint`, `make format`, `make audit`, `make test`,
`make prod-check`.

## Structure

- `config/settings/` : base/dev/prod, URLs, healthcheck.
- `properties/` : annonces, images, favoris, formulaires, managers, services.
- `accounts/` : authentification, profil, dashboard.
- `contacts/` : demandes de contact.
- `tests/` : tests transverses (healthcheck, design system).
- `templates/` : templates globaux et composants réutilisables.
- `static/` : design system CSS natif, JavaScript, polices et images.
- `deploy/` : Nginx + guide VPS.
- `systemd/` : service Gunicorn.
