"""Run this before deployment to catch missing production configuration."""

import os
import sys


def present(name):
    return bool(os.getenv(name, "").strip())


def main():
    required = ("SECRET_KEY", "JWT_SECRET_KEY", "DATABASE_URL", "ADMIN_NAME", "ADMIN_EMAIL", "ADMIN_PASSWORD", "FRONTEND_URL")
    missing = [name for name in required if not present(name)]
    database_url = os.getenv("DATABASE_URL", "")
    warnings = []
    if database_url and not database_url.startswith(("postgresql://", "postgresql+psycopg://")):
        warnings.append("DATABASE_URL is not PostgreSQL.")
    if any("localhost" in os.getenv(name, "") or "127.0.0.1" in os.getenv(name, "") for name in ("FRONTEND_URL", "CORS_ORIGINS")):
        warnings.append("FRONTEND_URL or CORS_ORIGINS still contains a local address.")
    if not all(present(name) for name in ("MAIL_HOST", "MAIL_FROM")):
        warnings.append("SMTP is not configured; password-reset emails will not be delivered.")
    if not present("UPLOAD_FOLDER"):
        warnings.append("UPLOAD_FOLDER is not set; configure a persistent mounted disk in production.")

    if missing:
        print("BLOCKED — missing required production variables:", ", ".join(missing))
    else:
        print("PASS — required production variables are present.")
    for warning in warnings:
        print("WARNING —", warning)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
