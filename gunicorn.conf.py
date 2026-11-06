"""
Configuration Gunicorn — Immo Platform.

Utilisée par systemd :
    gunicorn --config gunicorn.conf.py config.wsgi:application
"""

from pathlib import Path

# Répertoire de travail = racine du projet.
chdir = str(Path(__file__).resolve().parent)

# Écoute — Nginx fait office de reverse proxy devant Gunicorn.
bind = "0.0.0.0:8000"

# 3 workers synchrones : adapté à un petit VPS (2 vCPU).
workers = 3
worker_class = "sync"

timeout = 60
graceful_timeout = 30
keepalive = 5

# Logs vers stdout/stderr (collectés par journald via systemd).
accesslog = "-"
errorlog = "-"
loglevel = "info"
capture_output = True

# Recyclage des workers pour limiter les fuites mémoire.
max_requests = 1000
max_requests_jitter = 100

# Nginx est le seul à parler à Gunicorn.
forwarded_allow_ips = "127.0.0.1"
proxy_allow_ips = "127.0.0.1"
