#!/bin/sh
set -e

python - <<'PY'
import os
import socket
import sys
import time
from urllib.parse import urlparse


def wait_for_target(name: str, host: str, port: int, timeout: int = 60) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=3):
                print(f"{name} ready at {host}:{port}")
                return
        except OSError:
            time.sleep(1)
    print(f"{name} not reachable at {host}:{port}", file=sys.stderr)
    sys.exit(1)


db_engine = os.getenv("DB_ENGINE", "")
if "postgresql" in db_engine:
    wait_for_target(
        "postgres",
        os.getenv("DB_HOST", "postgres"),
        int(os.getenv("DB_PORT", "5432")),
    )

broker_url = os.getenv("CELERY_BROKER_URL", "")
if broker_url.startswith("redis://"):
    parsed = urlparse(broker_url)
    wait_for_target("redis", parsed.hostname or "redis", parsed.port or 6379)
PY

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    python manage.py migrate --noinput
fi

if [ "${COLLECT_STATIC:-false}" = "true" ]; then
    python manage.py collectstatic --noinput
fi

if [ "${CREATE_SUPERUSER:-false}" = "true" ]; then
    python - <<'PY'
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()
username = os.getenv("DJANGO_SUPERUSER_USERNAME")
email = os.getenv("DJANGO_SUPERUSER_EMAIL", "")
password = os.getenv("DJANGO_SUPERUSER_PASSWORD")

if username and password and not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f"superuser created: {username}")
else:
    print("superuser creation skipped")
PY
fi

exec "$@"
