# Déploiement — Immo Platform sur Ubuntu 22.04

Guide pas-à-pas pour un VPS Ubuntu 22.04 avec Nginx, Gunicorn, PostgreSQL 16
et HTTPS via Let's Encrypt.

Architecture cible :

```text
Internet → Nginx (80/443) → Gunicorn (127.0.0.1:8000) → Django
                ├── /static/ → /var/www/immo-platform/staticfiles/
                ├── /media/  → /var/www/immo-platform/media/
                └── /health/ → Django
```

## 1. Prérequis

- Ubuntu 22.04, accès `sudo`.
- Un domaine (ex. `example.com`) avec un enregistrement DNS `A` vers le VPS.
- Les ports 80 et 443 ouverts.

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git curl build-essential nginx certbot python3-certbot-nginx
```

### Python 3.12

```bash
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3.12-dev
```

### Node.js 20+

```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
node --version   # >= 20
```

### PostgreSQL 16

```bash
sudo install -d /usr/share/postgresql-common/pgdg
curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc \
  | sudo gpg --dearmor -o /usr/share/keyrings/postgresql.gpg
echo "deb [signed-by=/usr/share/keyrings/postgresql.gpg] \
http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" \
  | sudo tee /etc/apt/sources.list.d/pgdg.list
sudo apt update
sudo apt install -y postgresql-16
```

## 2. Utilisateur et code

```bash
sudo adduser --system --group --home /var/www/immo-platform immo
sudo usermod -aG www-data immo
sudo mkdir -p /var/www/immo-platform
sudo chown immo:www-data /var/www/immo-platform

sudo -u immo git clone https://github.com/your-org/immo-platform.git /var/www/immo-platform
cd /var/www/immo-platform
```

> Adapter l'URL du dépôt. Le dossier doit appartenir à `immo`, groupe `www-data`.

## 3. Dépendances Python et assets

```bash
sudo -u immo python3.12 -m venv /var/www/immo-platform/venv
sudo -u immo /var/www/immo-platform/venv/bin/pip install --upgrade pip
sudo -u immo /var/www/immo-platform/venv/bin/pip install -r /var/www/immo-platform/requirements.txt

cd /var/www/immo-platform/theme/static_src
sudo -u immo npm ci
sudo -u immo npm run build

# Dossiers inscriptibles par le service (uploads + logs rotatifs)
sudo -u immo mkdir -p /var/www/immo-platform/media /var/www/immo-platform/logs
sudo chown -R immo:www-data /var/www/immo-platform/media /var/www/immo-platform/logs
```

## 4. Base de données

```bash
sudo -u postgres psql -c "CREATE USER immo WITH PASSWORD 'CHANGER_CE_MOT_DE_PASSE';"
sudo -u postgres psql -c "CREATE DATABASE immo OWNER immo;"
```

## 5. Variables d'environnement

Créer `/var/www/immo-platform/.env` (propriétaire `immo`, permissions `600`) :

```dotenv
DJANGO_SETTINGS_MODULE=config.settings.prod
SECRET_KEY=generer-une-cle-aleatoire-longue
DEBUG=False
ALLOWED_HOSTS=example.com,www.example.com
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
DATABASE_URL=postgres://immo:CHANGER_CE_MOT_DE_PASSE@127.0.0.1:5432/immo

DEFAULT_FROM_EMAIL=noreply@example.com
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=user
EMAIL_HOST_PASSWORD=secret
EMAIL_USE_TLS=True
ADMIN_EMAIL=admin@example.com

# Optionnel
SENTRY_DSN=
SENTRY_ENVIRONMENT=production
```

```bash
sudo chown immo:www-data /var/www/immo-platform/.env
sudo chmod 600 /var/www/immo-platform/.env
```

Générer une clé :

```bash
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## 6. Migrations, statiques et vérifications

```bash
cd /var/www/immo-platform
sudo -u immo venv/bin/python manage.py migrate --noinput
sudo -u immo venv/bin/python manage.py collectstatic --noinput
sudo -u immo venv/bin/python manage.py check --deploy
sudo -u immo venv/bin/python manage.py createsuperuser
```

`check --deploy` doit remonter le moins d'avertissements possible. Les
avertissements HSTS/cookies doivent être absents grâce à `config.settings.prod`.

## 7. Gunicorn via systemd

```bash
sudo cp /var/www/immo-platform/systemd/immo.service /etc/systemd/system/immo.service
sudo systemctl daemon-reload
sudo systemctl enable --now immo
sudo systemctl status immo
```

Logs :

```bash
sudo journalctl -u immo -f
```

## 8. Nginx

Adapter `server_name` et les chemins dans `deploy/nginx.conf`, puis :

```bash
sudo cp /var/www/immo-platform/deploy/nginx.conf /etc/nginx/sites-available/immo
sudo ln -s /etc/nginx/sites-available/immo /etc/nginx/sites-enabled/immo
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

## 9. HTTPS

```bash
sudo certbot --nginx -d example.com -d www.example.com
```

Certbot installe le certificat, ajoute la redirection HTTP → HTTPS et programme
le renouvellement automatique. Vérifier :

```bash
sudo systemctl status certbot.timer
```

## 10. Vérification finale

```bash
curl -f https://example.com/health/
curl -I https://example.com/static/css/dist/styles.css
curl -I https://example.com/admin/login/
```

Attendu : `200` sur `/health/`, `200` sur le CSS, `200` sur l'admin.

## 11. Mise à jour

```bash
cd /var/www/immo-platform
sudo -u immo git pull --ff-only
sudo -u immo venv/bin/pip install -r requirements.txt
sudo -u immo venv/bin/python manage.py migrate --noinput
sudo -u immo venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart immo
curl -f https://example.com/health/
```

## Dépannage

| Symptôme | Piste |
|---|---|
| `502 Bad Gateway` | `sudo journalctl -u immo -n 100` ; Gunicorn écoute-t-il sur `127.0.0.1:8000` ? |
| CSS absent | `collectstatic` exécuté ? Droits sur `staticfiles/` ? `sudo nginx -t` ? |
| `DisallowedHost` | `ALLOWED_HOSTS` doit contenir le domaine exact. |
| Erreur CSRF | `CSRF_TRUSTED_ORIGINS` doit contenir `https://example.com`. |
| Erreur PostgreSQL | `DATABASE_URL`, service `postgresql` actif, mot de passe correct. |
| Fichiers non uploadables | Droits de `media/` pour `immo:www-data`. |

Créer les dossiers média/logs si nécessaire :

```bash
sudo -u immo mkdir -p /var/www/immo-platform/media /var/www/immo-platform/logs
sudo chown -R immo:www-data /var/www/immo-platform/media /var/www/immo-platform/logs
```
