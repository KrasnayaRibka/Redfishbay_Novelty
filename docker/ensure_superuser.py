"""
Create Django superuser on startup if DJANGO_SUPERUSER_PASSWORD is set and user does not exist.

Author: Vadim Kalinin <vadimakalin@gmail.com>
"""
import os
import sys


def main() -> int:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "redfishbay.settings")
    import django

    django.setup()

    password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "").strip()
    if not password:
        print("ensure_superuser: DJANGO_SUPERUSER_PASSWORD not set, skipping.")
        return 0

    from django.contrib.auth import get_user_model

    username = os.environ.get("DJANGO_SUPERUSER_NAME", "admin").strip() or "admin"
    email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "admin@localhost").strip() or "admin@localhost"

    User = get_user_model()
    if User.objects.filter(username=username).exists():
        print(f"ensure_superuser: user {username!r} already exists, skipping.")
        return 0

    User.objects.create_superuser(username, email, password)
    print(f"ensure_superuser: created superuser {username!r}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
