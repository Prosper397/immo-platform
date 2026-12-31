# Architecture — Immo Platform

Document de référence pour comprendre les choix techniques du projet.

## 1. Vue d'ensemble

Immo Platform est une application Django **server-rendered** (pas de SPA, pas
d'API REST pour l'instant). Le rendu HTML est assuré par Django Templates,
stylé par un design system CSS natif (section 8). Les interactions reposent sur
des formulaires HTML classiques, enrichis par un petit fichier JavaScript.

```text
Navigateur
   │
   ▼
Nginx (prod) ──► /static/, /media/ (fichiers)
   │
   ▼
Gunicorn ──► Django (URLs → Views → Services / Selectors → ORM → PostgreSQL)
                              │
                              ├── Templates + CSS natif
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
| `templates` (racine) | `base.html`, composants réutilisables, pages d'erreur. |
| `static` | Design system CSS, JavaScript, polices, icônes. |

Les modèles métier principaux vivent dans `properties` :

- `Property` : annonce (propriétaire, type, prix, surface, ville…).
- `PropertyImage` : photo d'annonce, avec indicateur `is_main`.
- `Favorite` : association unique `(user, property)`.
- `Contact` : demande de contact liée à une annonce.

## 3. Séparation des couches

| Couche | Rôle | Ne fait jamais |
|---|---|---|
| `views.py` | Traduit HTTP : formulaire, message, redirection | Requête ORM composée, règle métier |
| `forms.py` | Valide toute entrée, y compris les paramètres d'URL | Écrire en base |
| `services.py` | **Écrit** et applique les règles métier | Connaître la requête HTTP |
| `selectors.py` | **Lit** et précharge les relations affichées | Écrire en base |
| `managers.py` | Briques de filtrage chaînables | Connaître une page précise |
| `permissions.py` | Droits portés par l'annonce | |
| `images.py` | Validation et normalisation des photos | |

Principaux services :

```python
create_property_with_images(owner, form, formset) -> Property
update_property_with_images(form, formset) -> Property
toggle_favorite(user, property_) -> bool
submit_contact_request(property_, form, sender) -> Contact
set_read_state(contact, *, is_read)            # contacts/services.py
```

Pourquoi séparer lectures et écritures ?

- **Atomicité** : l'annonce et ses photos sont enregistrées ensemble ou pas du
  tout. Les fichiers déjà écrits sont supprimés si la transaction échoue.
- **Testabilité** : services et sélecteurs se testent sans passer par HTTP.
- **Performance** : le préchargement est décidé à un seul endroit, et un test
  vérifie que le nombre de requêtes ne dépend pas du nombre d'annonces.

Les dépendances vont dans un seul sens : `accounts` et `contacts` utilisent
`properties`, jamais l'inverse. C'est pourquoi `ContactForm`, affiché sur la
fiche d'annonce, vit dans `properties`.

## 4. Manager & QuerySet

`PropertyQuerySet` (`properties/managers.py`) expose des méthodes chaînables :

| Méthode | Rôle |
|---|---|
| `published()` | Annonces publiées uniquement. |
| `visible_to(user)` | Annonces publiées, plus les brouillons de l'utilisateur. |
| `by_city(city)` | Filtre ville (insensible à la casse). |
| `by_transaction(type)` | Location / vente. |
| `by_property_type(type)` | Appartement, studio, villa… |
| `by_max_price(price)` | Prix maximal. |
| `by_owner(user)` | Annonces d'un utilisateur. |
| `search(query)` | Recherche titre + description + ville. |
| `with_owner()` / `with_images()` | Préchargement du propriétaire / des photos. |
| `with_owner_and_images()` | Les deux, pour les listes et le détail. |

`visible_to` est la règle unique de confidentialité des brouillons : la fiche,
les favoris et le contact l'utilisent tous.

## 5. Formulaires et photos

- `PropertyForm` valide les champs métier : prix entre 1 000 et 9 999 999 999,
  surface entre 5 et 10 000 m², vente à partir de 1 000 000.
- `PropertyFilterForm` valide les paramètres d'URL ; un critère invalide est
  ignoré au lieu de provoquer une erreur 500.
- `ContactForm` valide l'email, refuse les domaines jetables et contrôle le
  téléphone.
- `PropertyImageFormSet` : 6 photos maximum, modifiables à la création comme à
  la modification. Le service garantit une seule photo principale.

Traitement d'une photo envoyée (`properties/images.py`) :

1. **Validation** : 5 Mo maximum, de 320 × 240 à 6 000 pixels de côté, format
   JPEG, PNG ou WebP déterminé par le contenu et non par l'extension, décodage
   complet pour refuser un fichier tronqué.
2. **Réencodage en WebP**, 2 048 pixels au plus. Les octets envoyés ne sont
   jamais conservés : les métadonnées EXIF, dont la position GPS du logement,
   disparaissent.
3. **Nom aléatoire** (UUID), qui ne révèle pas le nom d'origine.

Un signal `post_delete` supprime le fichier avec la photo, y compris lors de la
suppression en cascade d'une annonce.

## 6. Settings par environnement

Le module `config/settings/` est un package :

```text
config/settings/
├── __init__.py   # documentation du découpage
├── base.py       # réglages communs (apps, templates, i18n, logging…)
├── dev.py        # DEBUG=True, SQLite, console email, debug toolbar
├── prod.py       # DEBUG=False, PostgreSQL, SMTP, WhiteNoise, Sentry
└── test.py       # médias temporaires, hachage rapide
```

Sélection :

- `manage.py` → `config.settings.dev` par défaut.
- `config/wsgi.py` et `config/asgi.py` → `config.settings.prod` par défaut.
- Surcharge possible avec `DJANGO_SETTINGS_MODULE`.
- `pytest` et `manage.py test` → `config.settings.test`.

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

## 8. Front-end : design system CSS natif

Le front-end utilise un design system CSS natif organisé en 5 couches (tokens, base, components, utilities, main), conformément à l'architecture cible du cours. Aucun framework CSS externe n'est utilisé : cela évite une dépendance Node dans un projet Python, garantit la maîtrise totale du rendu visuel et supprime le bug de compilation CSS constaté avec Tailwind.

| Fichier (`static/css/`) | Rôle |
|---|---|
| `tokens.css` | Seules valeurs brutes : couleurs, typographie, espacements, ombres. |
| `base.css` | Polices, remise à zéro, éléments HTML, focus. |
| `components.css` | Blocs BEM : bouton, carte, champ, menu, modale, galerie. |
| `utilities.css` | Mise en page : grille, pile, conteneur. |
| `main.css` | Point d'entrée : ordre des couches `@layer` et imports. |

Le front est à 100 % en CSS natif : **il ne reste aucune commande de build**. Le
navigateur reçoit les fichiers du dépôt, versionnés par `collectstatic` en
production.

- **Direction visuelle** : résidence contemporaine ouest-africaine. Ivoire, vert
  profond, terracotta et laiton ; un motif de claustra sert de signature.
- **`@layer`** fixe la priorité entre les fichiers, sans surenchère de
  spécificité.
- **Composants de gabarit** (`templates/components/`) : une carte ou un champ
  s'écrit à un seul endroit.
- **Amélioration progressive** : menus en `<details>`, modales en `<dialog>`.
  Sans JavaScript, la suppression passe par une page de confirmation.
- **Accessibilité** : contrastes AA testés, focus visible, navigation au clavier,
  `prefers-reduced-motion` respecté.
- **Aucun appel à un tiers** : polices (licence OFL) et icônes sont hébergées
  localement.

## 9. Sécurité

- `SECRET_KEY` vient de l'environnement ; la production refuse de démarrer si
  elle est absente, courte ou réservée au développement.
- Toute modification passe par POST avec jeton CSRF ; un GET sur ces routes est
  refusé (405).
- En prod : `SECURE_SSL_REDIRECT`, cookies `Secure`, HSTS, `X-Frame-Options:
  DENY`, `SECURE_CONTENT_TYPE_NOSNIFF`, `SECURE_REFERRER_POLICY`.
- `SECURE_PROXY_SSL_HEADER` fait confiance à `X-Forwarded-Proto` fourni par
  Nginx.
- `CSRF_TRUSTED_ORIGINS` limite les origines autorisées aux domaines HTTPS.
- Droits portés par l'annonce : tout inscrit peut publier et ne gère que ses
  biens. `OwnerRequiredMixin` renvoie 403 aux autres utilisateurs. Il n'y a pas
  de type de compte séparé, car une même personne peut être bailleur et chercher
  un logement.
- Les erreurs 500 sont envoyées aux admins et journalisées.

## 10. Observabilité

- **`/health/`** : vérifie `SELECT 1` sur la base et un aller-retour cache.
  Retourne 200 ou 503, sans détail sensible.
- **Sentry** : initialisé uniquement si `SENTRY_DSN` est présent ; intégration
  Django, `send_default_pii=False`.
- **Logs** : console en dev ; en prod, `logs/errors.log` avec
  `RotatingFileHandler` (10 Mo × 5), plus `django.request` et
  `django.security`.
- **Gunicorn** : logs stdout/stderr collectés par journald.

## 11. Tests

- Tests organisés par app : `properties/tests/`, `accounts/tests/`,
  `contacts/tests/`, plus `tests/` pour les tests transverses.
- Couverture fonctionnelle : modèles, managers, formulaires, vues, services,
  permissions, favoris, contact, healthcheck.
- Isolation : aucun test n'écrit dans `media/`. `conftest.py` donne à chaque
  test un dossier temporaire ; `config.settings.test` protège aussi
  `manage.py test`, qui ignore conftest.
- Données de test partagées dans `tests/factories.py`.
- Exécution locale : `pytest -q` ou `python manage.py test`.
- `tests/test_design_system.py` contrôle le CSS servi : couches présentes, aucune
  classe ni icône orpheline, contrastes AA, aucune dépendance Node. Les tests de
  vues ne dépendent d'aucune classe CSS.
- CI : PostgreSQL 16, `manage.py check`, `pytest`, contrôle des
  migrations et audit `pip-audit`.

## 12. Données de démonstration

`python manage.py seed_demo` remplit une base avec des annonces crédibles. Le code
est réparti selon les mêmes responsabilités que le reste du projet :

| Module | Rôle |
|---|---|
| `properties/demo/catalog.py` | Décrit les données, sans base ni fichier. |
| `properties/demo/pictures.py` | Dessine les photos en mémoire. |
| `properties/demo/seeder.py` | Écrit en base et sur le disque. |
| `management/commands/seed_demo.py` | Options et affichage. |

- **Idempotence** : le catalogue est déterministe, l'annonce n° 7 est toujours la
  même. Elle est reconnue par son propriétaire et son titre, donc sans colonne
  technique ni migration.
- **Tout ou rien** : une transaction couvre la base. En cas d'échec, seuls les
  fichiers écrits par l'exécution en cours sont supprimés. Le signal
  `post_delete` ne peut pas effacer de photo valide, car il agit dans
  `transaction.on_commit`, jamais exécuté après un rollback.
- **Photos** : elles passent par la même validation et la même conversion que
  celles d'un utilisateur.
- **Sécurité** : refus par défaut si `DEBUG=False`, mot de passe aléatoire absent
  des journaux, emails en `.example` (domaine réservé), arrêt avant toute écriture
  si un identifiant appartient à un vrai compte.

## 13. Déploiement

Topologie cible sur Ubuntu 22.04 :

```text
systemd (immo.service)
   └── Gunicorn (3 workers, 127.0.0.1:8000)
         └── Django (config.settings.prod)
PostgreSQL 16 (service local)
Nginx (80/443, TLS Certbot, static + media)
```

Le guide détaillé est dans [`deploy/README.md`](../deploy/README.md).

## 14. Choix assumés et évolutions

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
