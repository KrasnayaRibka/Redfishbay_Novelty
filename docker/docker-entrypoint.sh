#!/bin/sh
cd /app

# Do not abort container startup if DB schema/migration history mismatch (fix migrations manually if needed).
python manage.py migrate --noinput || echo "docker-entrypoint: migrate failed, continuing startup."
PYTHONPATH=/app python docker/ensure_superuser.py || echo "docker-entrypoint: ensure_superuser failed, continuing startup."

exec "$@"
