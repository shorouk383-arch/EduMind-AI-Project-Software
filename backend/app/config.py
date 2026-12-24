import os
import secrets
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Config:
    """Runtime configuration. Secrets only come from environment variables."""

    # A local session secret is generated when no environment secret is supplied.
    # Deployment must always set distinct, persistent values in the environment.
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    # PostgreSQL is configured through DATABASE_URL in production. The absolute
    # SQLite fallback makes the first local run work without a database server.
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'backend' / 'instance' / 'edumind.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    MAX_VIDEO_BYTES = 200 * 1024 * 1024
    # Compare uploads are processed independently and kept in memory only.
    MAX_COMPARE_UPLOAD_BYTES = int(os.getenv("MAX_COMPARE_UPLOAD_BYTES", str(50 * 1024 * 1024)))
    MAX_MULTIPART_OVERHEAD_BYTES = int(os.getenv("MAX_MULTIPART_OVERHEAD_BYTES", str(2 * 1024 * 1024)))
    MAX_CONTENT_LENGTH = max(MAX_VIDEO_BYTES, MAX_COMPARE_UPLOAD_BYTES) + MAX_MULTIPART_OVERHEAD_BYTES
    # Point this to a mounted persistent disk in production.
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(PROJECT_ROOT / "uploads"))
    STORAGE_PROVIDER = os.getenv("STORAGE_PROVIDER", "local").lower()
    S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "")
    S3_REGION = os.getenv("S3_REGION", "us-east-1")
    S3_BUCKET = os.getenv("S3_BUCKET", "")
    S3_ACCESS_KEY_ID = os.getenv("S3_ACCESS_KEY_ID", "")
    S3_SECRET_ACCESS_KEY = os.getenv("S3_SECRET_ACCESS_KEY", "")
    AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama")
    # Paraphrasing is served by a local Ollama instance only.  Do not point this
    # setting at a public host: the provider validates it before making a call.
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
    OLLAMA_TIMEOUT_SECONDS = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "60"))
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_TIMEOUT_SECONDS = int(os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))
    PARAPHRASE_MAX_CHARS = int(os.getenv("PARAPHRASE_MAX_CHARS", "12000"))
    HUGGINGFACE_API_KEY = os.getenv("HUGGINGFACE_API_KEY", "")
    CORS_ORIGINS = list(dict.fromkeys([
        "http://localhost:5173", "http://localhost:5174", "http://127.0.0.1:5173",
        # Vite selects the next available local port when its default is in use.
        # Authenticated multipart requests preflight, so allow those local dev
        # origins instead of making an otherwise healthy upload look offline.
        r"^http://(localhost|127\.0\.0\.1):\d+$",
        *(origin for origin in (value.strip() for value in os.getenv("CORS_ORIGINS", "").split(","))
          if origin and origin != "*"),
    ]))
    CORS_RESOURCES = {r"/api/.*": {"origins": CORS_ORIGINS}}
    CORS_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS = ["Content-Type", "Authorization"]
    CORS_SUPPORTS_CREDENTIALS = True
    AUTO_CREATE_SCHEMA = os.getenv("EDUMIND_AUTO_CREATE_SCHEMA", "1").lower() in {"1", "true", "yes"}
    ADMIN_NAME = os.getenv("ADMIN_NAME", "")
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
    # Password-reset email is optional locally and configured only on the server.
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://127.0.0.1:5173").rstrip("/")
    RESET_TOKEN_MAX_AGE = int(os.getenv("RESET_TOKEN_MAX_AGE", "3600"))
    MAIL_HOST = os.getenv("MAIL_HOST", "")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "true").lower() in {"1", "true", "yes"}
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_FROM = os.getenv("MAIL_FROM", "")
