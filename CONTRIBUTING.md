# Contribuer à Immo Platform

## Prérequis

- Python 3.12+
- Node.js (Tailwind CSS v4 + daisyUI)
- Git

## Installation

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py runserver
```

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
test: add models/views/managers/forms tests (63 total)
chore: add pyproject, ruff, black, pinned requirements
```

Règles :

- Message à l'impératif, en anglais, sans point final.
- Un commit = un changement cohérent.
- Ne jamais committer `venv/`, `node_modules/`, `db.sqlite3` ou les fichiers media.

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
```

- `ruff check .` doit retourner **0 avertissement**.
- Le code est formaté avec `black` (line-length 100).
- Les migrations sont exclues du lint/format.

## Structure

- `config/` : réglages et routage principal.
- `properties/` : annonces, images, favoris, formulaires, managers, services.
- `accounts/` : authentification, profil, dashboard.
- `contacts/` : demandes de contact.
- `templates/` : templates globaux (base, navbar, footer).
- `theme/` : intégration Tailwind/daisyUI.
