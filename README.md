# Immo Platform

[![CI](https://github.com/your-org/immo-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/immo-platform/actions/workflows/ci.yml)
![Django](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)

Plateforme de location et de vente d'appartements, studios, villas et terrains.
Application Django server-rendered avec un design system CSS natif, prête pour
un déploiement VPS (Gunicorn + Nginx + PostgreSQL + WhiteNoise).

> Remplacer `your-org/immo-platform` dans le badge CI par le chemin réel du
> dépôt GitHub.

## Fonctionnalités

- Annonces immobilières : création, modification, suppression, publication.
- Upload de photos (formset inline, 6 maximum) avec photo principale.
- Recherche plein texte et filtres : ville, transaction, type, prix maximum.
- Tri par prix croissant/décroissant ou date.
- Favoris utilisateur, tableau de bord et gestion du profil.
- Demandes de contact avec validation email et notification au propriétaire.
- Administration Django personnalisée.
- Interface responsive et accessible (AA), design system CSS natif sur mesure.

## Stack

| Composant | Version / rôle |
|---|---|
| Python | 3.12 |
| Django | 6.1 |
| Base de données | SQLite (dev) / PostgreSQL 16 (prod) |
| CSS | 100 % natif, sans framework ni compilation |
| Serveur | Gunicorn + Nginx (prod) |
| Statiques | WhiteNoise + `CompressedManifestStaticFilesStorage` |
| Supervision | Sentry (optionnel), `/health/`, logs rotatifs |
| Qualité | ruff, black, pytest, pip-audit |
| CI/CD | GitHub Actions (lint, tests PostgreSQL, migrations, audit) |

## Prérequis

- Python 3.12+
- Git
- PostgreSQL 16 **optionnel** en local (Docker fourni), SQLite suffit pour démarrer
- Docker + Docker Compose **optionnel** (PostgreSQL + Redis de développement)

## Installation

### 1. Cloner et créer l'environnement

```bash
git clone https://github.com/your-org/immo-platform.git
cd immo-platform

python3.12 -m venv venv

# Linux / macOS
source venv/bin/activate

# Windows PowerShell
.\venv\Scripts\Activate.ps1

pip install -r requirements-dev.txt
```

### 2. Configurer l'environnement

```bash
cp .env.example .env
```

Éditer `.env` si nécessaire. En développement, les valeurs par défaut suffisent
(SQLite, email console). `DJANGO_SETTINGS_MODULE=config.settings.dev` est la
valeur par défaut de `manage.py`.

Le CSS est natif : aucune commande de build n'est nécessaire.

### 3. Base de données et démarrage

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Ouvrir <http://127.0.0.1:8000/>.

### Données de démonstration (optionnel)

```bash
python manage.py seed_demo              # 24 annonces, 8 comptes, photos, favoris, messages
python manage.py seed_demo --count 40   # complète jusqu'à 40 annonces
```

La commande affiche **une seule fois** le mot de passe généré pour les comptes
démo. Exemples d'identifiants : `ama.mensah` (propriétaire), `komlan.dossou`
(visiteur).

| Option | Rôle |
|---|---|
| `--count` | Nombre total d'annonces à garantir (1 à 500). Un nombre plus petit ne supprime rien. |
| `--password` | **Développement uniquement.** Choisit le mot de passe de tous les comptes démo, y compris existants. |
| `--allow-production` | Autorise l'exécution si `DEBUG=False`. Incompatible avec `--password`. |

`--password` reste visible dans l'historique du terminal : ne pas y mettre un mot
de passe réel, et ne jamais l'écrire dans un script commité.

Relancer la commande ne duplique ni n'écrase rien. Une annonce est reconnue par
son propriétaire et son titre : si elle a été supprimée ou renommée, elle est
recréée.

### PostgreSQL local (optionnel)

```bash
docker compose -f docker-compose.dev.yml up -d

# Dans .env :
# DATABASE_URL=postgres://immo:immo@127.0.0.1:5433/immo

python manage.py migrate
```

Le port **5433** évite le conflit avec un PostgreSQL déjà installé sur l'hôte.
Redis est démarré en parallèle pour les évolutions futures (Celery/cache).

## Variables d'environnement

| Variable | Défaut | Description |
|---|---|---|
| `DJANGO_SETTINGS_MODULE` | `config.settings.dev` | Module de settings (`dev` ou `prod`) |
| `SECRET_KEY` | clé de dev | **Obligatoire en prod**, 50 caractères aléatoires minimum |
| `DEBUG` | `True` | `False` en production |
| `ALLOWED_HOSTS` | `127.0.0.1,localhost` | Hôtes autorisés, séparés par des virgules |
| `CSRF_TRUSTED_ORIGINS` | origines locales | Origines HTTPS de confiance en prod |
| `DATABASE_URL` | vide (SQLite) | URL PostgreSQL en prod (obligatoire) |
| `DEFAULT_FROM_EMAIL` | `noreply@immo-platform.local` | Expéditeur des emails |
| `EMAIL_HOST` | vide | Serveur SMTP (prod) |
| `EMAIL_PORT` | `587` | Port SMTP |
| `EMAIL_HOST_USER` | vide | Utilisateur SMTP |
| `EMAIL_HOST_PASSWORD` | vide | Mot de passe SMTP |
| `EMAIL_USE_TLS` | `True` | TLS SMTP |
| `ADMIN_EMAIL` | `admin@localhost` | Destinataire des erreurs |
| `SENTRY_DSN` | vide | Active Sentry si renseigné |
| `SENTRY_ENVIRONMENT` | `production` | Environnement Sentry |
| `SENTRY_TRACES_SAMPLE_RATE` | `0.0` | Taux d'échantillonnage des traces |
| `SECURE_SSL_REDIRECT` | `True` (prod) | Redirection HTTPS (désactivable en test) |
| `SECURE_HSTS_SECONDS` | `31536000` (prod) | Durée HSTS |

La liste complète et commentée se trouve dans `.env.example`.

## Commandes utiles

Avec GNU Make :

| Commande | Effet |
|---|---|
| `make dev` | Serveur de développement |
| `make seed` | Données de démonstration (24 annonces) |
| `make test` | Suite de tests (pytest) |
| `make lint` | `ruff check .` + `black --check .` |
| `make format` | Correction ruff + formatage black |
| `make audit` | Audit des dépendances avec pip-audit |
| `make prod-check` | `manage.py check --deploy` avec les settings prod |
| `make collectstatic` | Collecte des statiques en mode prod |
| `make migrate` | Migrations en dev |
| `make db-up` / `make db-down` | PostgreSQL + Redis via Docker |

Sans Make (Windows) :

```powershell
python manage.py runserver
python manage.py test
ruff check .
black --check .
pytest -q
python manage.py makemigrations --check --dry-run
```

## Tests et qualité

```bash
python manage.py test          # suite Django
pytest -q                      # même suite via pytest (CI)
ruff check .                   # lint
black --check .                # formatage
python manage.py makemigrations --check --dry-run
```

La CI GitHub Actions exécute quatre jobs :

1. **lint** — ruff + black.
2. **test** — pytest sur PostgreSQL 16.
3. **migrations** — échec si une migration manque.
4. **security** — `pip-audit` sur les dépendances de production.

## Structure du projet

```text
immo-platform/
├── config/
│   ├── settings/
│   │   ├── base.py          # réglages communs
│   │   ├── dev.py           # DEBUG, SQLite, debug toolbar
│   │   ├── prod.py          # PostgreSQL, SMTP, WhiteNoise, Sentry
│   │   └── test.py          # médias temporaires, hachage rapide
│   ├── health.py            # endpoint /health/
│   ├── urls.py              # routage racine
│   ├── asgi.py / wsgi.py
├── properties/              # annonces, images, favoris, managers, services
│   ├── managers.py          # PropertyQuerySet (filtres chaînables)
│   ├── selectors.py         # lectures (sans N+1)
│   ├── services.py          # écritures et règles métier
│   ├── images.py            # validation et normalisation des photos
│   ├── permissions.py       # accès réservé au propriétaire
│   ├── demo/                # catalogue, photos et écriture des données démo
│   ├── management/commands/ # seed_demo
│   ├── forms.py             # formulaires + formset images
│   ├── views.py
│   ├── migrations/
│   ├── tests/
│   └── templates/properties/
├── accounts/                # authentification, profil, dashboard
├── contacts/                # demandes de contact
├── templates/               # base, pages d'erreur
│   └── components/          # navbar, carte, champ, badge, pagination…
├── static/
│   ├── css/                 # tokens, base, components, utilities, main
│   ├── js/app.js            # améliorations progressives
│   ├── fonts/               # Fraunces et Manrope (licence OFL)
│   └── img/                 # icônes, motif claustra, illustration
├── tests/                   # tests transverses (healthcheck, design system)
├── systemd/immo.service     # service Gunicorn
├── deploy/                  # nginx.conf + guide de déploiement
├── .github/workflows/ci.yml # CI GitHub Actions
├── gunicorn.conf.py
├── Makefile
├── manage.py
├── pyproject.toml           # ruff, black, pytest
└── requirements*.txt
```

## Déploiement

Guide complet pour Ubuntu 22.04 (Nginx, Gunicorn, PostgreSQL, Certbot) :
**[deploy/README.md](deploy/README.md)**.

En résumé :

```bash
pip install -r requirements.txt
python manage.py migrate --settings=config.settings.prod
python manage.py collectstatic --noinput --settings=config.settings.prod
sudo systemctl enable --now immo
```

## Architecture

Les choix d'architecture (apps, service layer, managers, settings séparés,
SQLite vs PostgreSQL) sont détaillés dans
**[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

## Licence

Projet privé — tous droits réservés.
