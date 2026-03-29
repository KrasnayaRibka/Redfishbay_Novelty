# Redfish Bay Novelty

A **Django 3.2** web application for publishing texts and books. Suited for real-time novels. In production it usually runs in **Docker** with **Gunicorn**; data is stored in **PostgreSQL**.

Live site running on this stack: [https://redfishbay.net/](https://redfishbay.net/)

## Requirements

- Python 3.11+ (for local runs without Docker)
- PostgreSQL
- Docker and Docker Compose (for the container)

## Quick start (Docker)

1. Copy the environment example and fill in real values:

   ```bash
   copy .env.example .env
   ```

   On Linux/macOS: `cp .env.example .env`

2. In `.env`, set at least:

   - `DJANGO_SECRET_KEY` — a long random string (in Docker Compose, escape `$` in the key as `$$`).
   - Database connection: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`.
   - For a container on Windows/WSL, PostgreSQL on the host is usually reached via `DB_HOST=host.docker.internal` (`docker-compose.yml` already includes `extra_hosts` for this).

3. Build the image and start the service:

   ```bash
   docker compose build web
   docker compose up -d
   ```

4. Open in the browser: **http://127.0.0.1:8002/** (port `8002` is mapped to `8000` inside the container).

### Django superuser

On container start, `docker/ensure_superuser.py` can create an admin account if `DJANGO_SUPERUSER_PASSWORD` is set in `.env` and no user with that name exists yet. See variable names in **`.env.example`**.

Admin: **http://127.0.0.1:8002/admin/**

### What the entrypoint does

`docker/docker-entrypoint.sh` runs `migrate`, then `ensure_superuser`, then starts Gunicorn. If migrations fail (e.g. schema mismatch with a DB dump), the container still tries to bring up the web server; you may need to fix migrations manually.

### Restoring tables from a backup

If PostgreSQL tables were not created by `migrate` or the database is empty, you can restore schema and data from a backup in the **`db_dimp`** directory: take the dump file from there and restore it into the database using the credentials from `.env` (`DB_NAME`, `DB_USER`, `DB_HOST`, `DB_PORT`, `DB_PASSWORD`). The exact command depends on the file format (e.g. PostgreSQL custom format — `pg_restore`, plain SQL — `psql`). Before restoring, ensure the target database exists and the user has sufficient privileges.

## Local run (without Docker)

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Configure `.env`, make sure PostgreSQL is reachable at `DB_HOST` from `.env`, then:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

## Environment variables

See **`.env.example`** for the full list and comments.

## Project layout (short)

| Path | Purpose |
|------|---------|
| `redfishbay/` | Django settings, `urls`, WSGI |
| `texts/` | Main app: models, views, templates |
| `images/` | Image handling |
| `docker/` | Entrypoint and superuser script |
| `db_dimp/` | Database backups for manual table restore |
| `redfishbay/media/` | Media files (mounted from the host in Docker) |

## Main URLs

- `/` — home  
- `/books`, `/authors`, `/search` — lists and search  
- `/book/<slug>/`, `/author/<slug>/`, `/text/...` — books, authors, texts  

## Dependencies

See **`requirements.txt`**: Django, psycopg2, Gunicorn, Celery (project dependency), Google API client, Pillow, EbookLib, etc.

## Author

Vadim Kalinin — [vadimakalin@gmail.com](mailto:vadimakalin@gmail.com)
