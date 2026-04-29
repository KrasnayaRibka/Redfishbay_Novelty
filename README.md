# Redfishbay — Digital Library Platform

Live: https://redfishbay.net/

Production web application for browsing, reading, and downloading books in EPUB format.

Designed, built, and operated by a single engineer.

---

## 🚀 What This Is

Redfishbay is an online library system that allows users to:

- browse a collection of books
- read content directly in the browser
- download books in EPUB format

The system is currently running in production and actively evolving.

---

## 📊 Production Context

- Live production system
- Full ownership (backend, frontend, infrastructure)
- Independently developed and maintained

---

## 🧠 Why It Exists

The project was built as a real-world system to explore:

- full product development by a single engineer
- long-term system evolution
- architecture decisions under real constraints

It is not a demo — it is an actively running system.

---

## 🏗 Architecture

- Backend: Django (или уточни)
- Frontend: Vue.js
- Database: (добавь)
- Infrastructure: Docker, Nginx, Linux

System characteristics:

- server-rendered + API-driven components (если применимо)
- clear separation between layers
- production-oriented deployment

---

## ⚠️ Engineering Challenges

- Designing a complete system as a solo engineer
- Handling file storage and delivery (EPUB)
- Maintaining performance for content-heavy operations
- Structuring the system for future extensibility

---

## 🔑 Key Design Decisions

### Controlled access model
The system is not fully open — access is intentionally limited, simplifying moderation and system control.

### Simplicity over premature scaling
Architecture is designed to evolve gradually instead of over-engineering early.

### Full ownership approach
The system is structured to be maintainable by a single engineer while still supporting growth.

---

## ⚖️ Trade-offs

- Limited public access reduces immediate scalability of the product
- Full ownership increases responsibility but improves consistency
- Simpler architecture today in exchange for flexibility tomorrow

---

## 🧪 Running Locally

```bash
docker-compose up --build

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

## Notes

This is a real production system, not a demo or tutorial project.

## Author

Senior full-stack engineer with 15+ years of experience designing and operating production systems.

Focused on building complete, maintainable systems end-to-end.

Vadim Kalinin — [vadimakalin@gmail.com](mailto:vadimakalin@gmail.com)
