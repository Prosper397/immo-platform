# Architecture — Immo Platform

Document de référence pour comprendre les choix techniques du projet.

## 1. Vue d'ensemble

Immo Platform est une application Django **server-rendered** (pas de SPA, pas
d'API REST pour l'instant). Le rendu HTML est assuré par Django Templates,
stylé avec Tailwind CSS v4 + daisyUI. Les interactions dynamiques sont limitées
à des formulaires HTML classiques et à quelques POST (favoris, messages).

```text
Navigateur
   │
   ▼
Nginx (prod) ──► /static/, /media/ (fichiers)
   │
   ▼
Gunicorn ──► Django (URLs → Views → Services → ORM → PostgreSQL)
                              │
                              ├── Templates + Tailwind/daisyUI
                              └── /health/ (DB + cache)
```

En développement, `runserver` remplace Gunicorn/Nginx et SQLite remplace
PostgreSQL.

## 2. Applications

| App | Responsabilité |
|---|---|
| `properties` | Annonces, photos, favoris, filtres, services métier, managers ORM. |
| `accounts` | Inscription, connexion, déconnexion, profil, dashboard. |
| `contacts` | Boîte de réception des demandes de contact. |
| `config` | Settings par environnement, URLs racine, healthcheck, WSGI/ASGI. |
| `theme` | Intégration django-tailwind, template de démonstration. |
| `templates` (racine) | `base.html`, navbar, footer, pages d'erreur. |

Les modèles métier principaux vivent dans `properties` :

- `Property` : annonce (propriétaire, type, prix, surface, ville…).
- `PropertyImage` : photo d'annonce, avec indicateur `is_main`.
- `Favorite` : association unique `(user, property)`.
- `Contact` : demande de contact liée à une annonce.

## 3. Couche service

Les vues ne contiennent pas de logique métier complexe. Les opérations
réutilisables sont centralisées dans `properties/services.py` :

```python
create_property_with_images(user, form, formset) -> Property
create_contact_request(property_, form) -> Contact
send_contact_email(contact) -> None
```

Pourquoi ?

- **Pas de duplication** : la création d'un contact existe dans la fiche
  annonce (`PropertyDetailView.post`) et dans `contacts:send`.
- **Testabilité** : les services peuvent être testés sans passer par HTTP.
- **Cohérence transactionnelle** : la création de l'annonce et de ses images
  est regroupée au même endroit, ce qui facilitera l'ajout d'une transaction
  atomique si le volume augmente.

Les vues restent responsables de : validation de formulaire, permissions,
messages utilisateur et redirections.

## 4. Manager & QuerySet

`PropertyQuerySet` (`properties/managers.py`) expose des méthodes chaînables :

| Méthode | Rôle |
|---|---|
| `published()` | Annonces publiées uniquement. |
| `by_city(city)` | Filtre ville (insensible à la casse). |
| `by_transaction(type)` | Location / vente. |
| `by_property_type(type)` | Appartement, studio, villa… |
| `by_max_price(price)` | Prix maximal. |
| `by_owner(user)` | Annonces d'un utilisateur. |
| `search(query)` | Recherche titre + description + ville. |
| `with_owner()` | `select_related("owner")`. |
| `with_images()` | `prefetch_related("images")`. |
| `with_owner_and_images()` | Les deux, pour les listes et le détail. |

Le manager est branché via `Property.objects = PropertyQuerySet.as_manager()`.
Les vues composent ces méthodes, ce qui évite les requêtes N+1 et garde les
filtres testables indépendamment de HTTP.

## 5. Formulaires et formset

- `PropertyForm` valide les champs métier :
  - prix entre 1 000 et 10¹² ;
  - surface entre 5 et 10 000 m² ;
  - vente : prix minimum 1 000 000.
- `PropertyImageFormSet` est un `inlineformset_factory` :
  - `extra=3`, `max_num=6`, `validate_max=True`, `can_delete=True` ;
  - préfixe `images` ;
  - enregistré via le service `create_property_with_images`.
- `ContactForm` valide l'email (format + liste noire de domaines jetables).

Le formset est rendu dans `property_form.html` avec le management form, les
erreurs de champ et les erreurs globales. Les photos ne sont éditables qu'à la
création (choix fonctionnel actuel).

## 6. Settings par environnement

Le module `config/settings/` est un package :

```text
config/settings/
├── __init__.py   # documentation du découpage
├── base.py       # réglages communs (apps, templates, i18n, logging…)
├── dev.py        # DEBUG=True, SQLite, console email, debug toolbar
└── prod.py       # DEBUG=False, PostgreSQL, SMTP, WhiteNoise, Sentry
```

Sélection :

- `manage.py` → `config.settings.dev` par défaut.
- `config/wsgi.py` et `config/asgi.py` → `config.settings.prod` par défaut.
- Surcharge possible avec `DJANGO_SETTINGS_MODULE`.
- `pytest` utilise `config.settings.dev` (voir `pyproject.toml`).

### Dev : SQLite

SQLite est choisi en développement pour :

- zéro configuration, fichier local `db.sqlite3` ;
- démarrage immédiat pour un nouveau contributeur ;
- tests rapides sans service externe.

### Prod : PostgreSQL

PostgreSQL est obligatoire en production pour :

- la concurrence réelle (plusieurs workers Gunicorn) ;
- les contraintes d'intégrité et index avancés ;
- les migrations fiables et les sauvegardes ;
- la compatibilité avec l'hébergement VPS standard.

La CI exécute toute la suite sur PostgreSQL, ce qui détecte les différences de
comportement entre SQLite et PostgreSQL avant la production.

## 7. Fichiers statiques et médias

| Environnement | Statiques | Médias |
|---|---|---|
| Dev | `runserver` + `STATICFILES_DIRS` | `runserver` (DEBUG) |
| Prod | WhiteNoise (`CompressedManifestStaticFilesStorage`) | Nginx (`/media/`) |

`collectstatic` copie les fichiers dans `staticfiles/`. WhiteNoise les sert
avec compression et cache long pour les fichiers versionnés. Nginx sert
directement `/static/` et `/media/` pour éviter de faire transiter les fichiers
par Gunicorn ; `gzip_static on` réutilise les `.gz` générés par WhiteNoise.

## 8. Sécurité

- `SECRET_KEY` et `DEBUG` viennent de l'environnement.
- En prod : `SECURE_SSL_REDIRECT`, cookies `Secure`, HSTS, `X-Frame-Options:
  DENY`, `SECURE_CONTENT_TYPE_NOSNIFF`, `SECURE_REFERRER_POLICY`.
- `SECURE_PROXY_SSL_HEADER` fait confiance à `X-Forwarded-Proto` fourni par
  Nginx.
- `CSRF_TRUSTED_ORIGINS` limite les origines autorisées aux domaines HTTPS.
- Les permissions sont vérifiées via `LoginRequiredMixin` /
  `UserPassesTestMixin` (propriétaire de l'annonce ou de la demande).
- Les erreurs 500 sont envoyées aux admins et journalisées.

## 9. Observabilité

- **`/health/`** : vérifie `SELECT 1` sur la base et un aller-retour cache.
  Retourne 200 ou 503, sans détail sensible.
- **Sentry** : initialisé uniquement si `SENTRY_DSN` est présent ; intégration
  Django, `send_default_pii=False`.
- **Logs** : console en dev ; en prod, `logs/errors.log` avec
  `RotatingFileHandler` (10 Mo × 5), plus `django.request` et
  `django.security`.
- **Gunicorn** : logs stdout/stderr collectés par journald.

## 10. Tests

- Tests organisés par app : `properties/tests/`, `accounts/tests/`,
  `contacts/tests/`, plus `tests/test_health.py`.
- Couverture fonctionnelle : modèles, managers, formulaires, vues, services,
  permissions, favoris, contact, healthcheck.
- Exécution locale : `python manage.py test` ou `pytest -q`.
- CI : PostgreSQL 16, build Tailwind, `manage.py check`, `pytest`, contrôle des
  migrations et audit `pip-audit`.

## 11. Déploiement

Topologie cible sur Ubuntu 22.04 :

```text
systemd (immo.service)
   └── Gunicorn (3 workers, 127.0.0.1:8000)
         └── Django (config.settings.prod)
PostgreSQL 16 (service local)
Nginx (80/443, TLS Certbot, static + media)
```

Le guide détaillé est dans [`deploy/README.md`](../deploy/README.md).

## 12. Choix assumés et évolutions

Choix actuels :

- Rendu serveur plutôt qu'API/SPA : simplicité, SEO, moins de surface d'attaque.
- Service layer léger plutôt qu'une architecture hexagonale complète : adapté à
  la taille du projet.
- SQLite en dev / PostgreSQL en prod : confort local et parité CI.
- WhiteNoise plutôt que S3 : aucun coût externe, adapté à un VPS unique.

Évolutions naturelles :

- **DRF** si une API mobile ou un front découplé est nécessaire.
- **Celery + Redis** pour les emails asynchrones, les notifications et les
  tâches d'image.
- **Stockage objet** (S3/Cloudinary) si les médias dépassent le disque du VPS.
- **Cache Redis** partagé entre workers Gunicorn.
- **Monitoring avancé** : Sentry Performance, métriques Prometheus, uptime.
- **Tests de charge** et politique de sauvegarde PostgreSQL automatisée.
