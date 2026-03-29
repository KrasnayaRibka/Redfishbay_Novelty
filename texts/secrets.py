"""
Google Drive / DB helpers — credentials come from environment (.env).

Author: Vadim Kalinin <vadimakalin@gmail.com>
"""
import os

from django.core.exceptions import ImproperlyConfigured


def get_google_drive_settings():
    """Paths and scopes for Google Docs API (service account JSON under KEYS_ROOT)."""
    from django.conf import settings

    filename = os.getenv('GOOGLE_SERVICE_ACCOUNT_JSON_FILE', '').strip()
    if not filename:
        raise ImproperlyConfigured(
            'Set GOOGLE_SERVICE_ACCOUNT_JSON_FILE in .env '
            '(filename of the JSON key inside the keys folder).'
        )
    return {
        'SERVICE_ACCOUNT_FILE': os.path.join(settings.KEYS_ROOT, filename),
        'SCOPES': ['https://www.googleapis.com/auth/documents.readonly'],
        'DISCOVERY_DOC': 'https://docs.googleapis.com/$discovery/rest?version=v1',
    }


DEFAULT_DB_SETTINGS = {
    'ENGINE': 'django.db.backends.postgresql',
    'NAME': os.getenv('DB_NAME', 'redfish'),
    'HOST': os.getenv('DB_HOST', 'localhost'),
    'USER': os.getenv('DB_USER', 'postgres'),
    'PASSWORD': os.getenv('DB_PASSWORD', ''),
    'PORT': int(os.getenv('DB_PORT', '5433')),
}
