"""
CHILO'S MONASTIR — Smart Menu
Configuration module.

Reads sensible defaults and lets every value be overridden through
environment variables so the same code can run locally or in production.
"""
import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _load_secret_key() -> str:
    """Return a stable secret key.

    Priority:
      1. SECRET_KEY environment variable (recommended in production).
      2. A locally generated file so sessions survive server restarts.
    """
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key

    key_file = os.path.join(BASE_DIR, ".secret_key")
    if os.path.exists(key_file):
        with open(key_file, "r", encoding="utf-8") as fh:
            key = fh.read().strip()
            if key:
                return key

    key = secrets.token_hex(32)
    try:
        with open(key_file, "w", encoding="utf-8") as fh:
            fh.write(key)
    except OSError:
        # Non-fatal: fall back to an in-memory key for this process only.
        pass
    return key


class Config:
    # --- Core ---------------------------------------------------------
    BASE_DIR = BASE_DIR
    SECRET_KEY = _load_secret_key()
    DATABASE = os.environ.get("DATABASE", os.path.join(BASE_DIR, "database.db"))

    # --- Uploads ------------------------------------------------------
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB per image
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

    # --- Sessions -----------------------------------------------------
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # --- Default administrator (used only on first database creation) -
    DEFAULT_ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    DEFAULT_ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "ChilosSmart2026")

    # --- Public site --------------------------------------------------
    # Stable public URL used to build the QR Code.
    # Change it in the admin dashboard or through the PUBLIC_BASE_URL env var.
    PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "http://localhost:5000")

    CURRENCY = "DT"
    DEFAULT_LANGUAGE = "fr"
    SUPPORTED_LANGUAGES = ("fr", "ar", "en")
