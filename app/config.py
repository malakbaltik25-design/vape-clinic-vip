"""Application configuration for the vape store platform."""
import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.environ.get("VAVE_DATA_DIR", os.path.join(BASE_DIR, "data"))
UPLOADS_DIR = os.environ.get("VAVE_UPLOADS_DIR", os.path.join(BASE_DIR, "app", "static", "uploads"))
for _d in (DATA_DIR, os.path.join(UPLOADS_DIR, "products"), os.path.join(UPLOADS_DIR, "custom")):
    os.makedirs(_d, exist_ok=True)


class Config:
    """Runtime configuration for the platform."""

    # Secret key MUST come from the environment in production (no hardcoded secret!).
    SECRET_KEY = os.environ.get("VAVE_SECRET_KEY", "").strip()
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "VAVE_DATABASE_URL", f"sqlite:///{os.path.join(DATA_DIR, 'vape_store.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = UPLOADS_DIR
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # 4 MB

    # Admin (overridable via environment; fixed defaults for first run)
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "elyaddak")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "elyaddak333")
    ADMIN_DEFAULT_ROLE = "admin"

    # Session hardening
    SESSION_COOKIE_NAME = "vape_store_session"
    SESSION_COOKIE_SECURE = os.environ.get("VAVE_SESSION_COOKIE_SECURE", "0") == "1"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=4)
