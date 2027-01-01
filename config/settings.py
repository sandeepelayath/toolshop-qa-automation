"""Environment-driven configuration for the Toolshop test framework.

Defaults match the locally started app (see scripts/start_app.sh). Every value
can be overridden with an environment variable so the same suite can run in CI
or against another deployment.
"""

from __future__ import annotations

import os


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw else default


# Application under test
UI_BASE_URL = os.getenv("PST_UI_BASE_URL", "http://localhost:4200").rstrip("/")
API_BASE_URL = os.getenv("PST_API_BASE_URL", "http://localhost:8091").rstrip("/")

# Database (host port is 3307 by default because the start script maps the
# container's 3306 to 3307 to avoid conflicts with a host MySQL instance).
DB_HOST = os.getenv("PST_DB_HOST", "127.0.0.1")
DB_PORT = _int_env("PST_DB_PORT", 3307)
DB_USER = os.getenv("PST_DB_USER", "user")
DB_PASSWORD = os.getenv("PST_DB_PASSWORD", "root")
DB_NAME = os.getenv("PST_DB_NAME", "toolshop")

# Seeded demo accounts (documented in the application's README)
CUSTOMER_EMAIL = os.getenv(
    "PST_CUSTOMER_EMAIL", "customer@practicesoftwaretesting.com"
)
CUSTOMER_PASSWORD = os.getenv("PST_CUSTOMER_PASSWORD", "welcome01")
CUSTOMER_FIRST_NAME = os.getenv("PST_CUSTOMER_FIRST_NAME", "Jane")
CUSTOMER_LAST_NAME = os.getenv("PST_CUSTOMER_LAST_NAME", "Doe")

ADMIN_EMAIL = os.getenv("PST_ADMIN_EMAIL", "admin@practicesoftwaretesting.com")
ADMIN_PASSWORD = os.getenv("PST_ADMIN_PASSWORD", "welcome01")

# HTTP defaults
HTTP_TIMEOUT_SECONDS = _int_env("PST_HTTP_TIMEOUT_SECONDS", 15)
