"""Settings, read from environment at call time (so tests can override)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

try:  # load SolarTrack/.env if present (real environment variables still win)
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

MAX_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_TYPES = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


def database_url() -> str:
    # MySQL example: mysql+pymysql://user:pass@localhost:3306/solar_monitor
    return os.getenv("DATABASE_URL") or f"sqlite:///{ROOT / 'dev.db'}"


def upload_dir() -> Path:
    return Path(os.getenv("UPLOAD_DIR") or ROOT / "uploads")


def extraction_mode() -> str:
    return os.getenv("EXTRACTION_MODE") or "gemini"  # "gemini" | "mock"


def gemini_model() -> str:
    # Model names change often: check Google's current list and set GEMINI_MODEL.
    return os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite"


def gemini_models() -> list[str]:
    """Main model first, then GEMINI_FALLBACK_MODELS (comma separated), no duplicates."""
    models = [gemini_model()]
    fallback_str = os.getenv("GEMINI_FALLBACK_MODELS")
    fallbacks = fallback_str.split(",") if fallback_str is not None else ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-3.5-flash"]
    for m in fallbacks:
        m = m.strip()
        if m and m not in models:
            models.append(m)
    return models


def jwt_secret_key() -> str:
    """Require a strong JWT_SECRET_KEY in .env outside pytest."""
    key = (os.getenv("JWT_SECRET_KEY") or "").strip()
    if len(key) >= 32:
        return key
    if os.getenv("PYTEST_CURRENT_TEST"):
        return "pytest-only-ephemeral-jwt-secret-key-at-least-32-chars"
    raise RuntimeError(
        "JWT_SECRET_KEY must be set in .env to a random string of at least 32 characters."
    )


def app_base_url() -> str:
    return (os.getenv("APP_BASE_URL") or "http://127.0.0.1:8000").rstrip("/")


def smtp_settings() -> dict:
    port_raw = (os.getenv("SMTP_PORT") or "587").strip()
    return {
        "host": (os.getenv("SMTP_HOST") or "").strip(),
        "port": int(port_raw) if port_raw.isdigit() else 587,
        "user": (os.getenv("SMTP_USER") or "").strip(),
        "password": os.getenv("SMTP_PASSWORD") or "",
        "from_addr": (os.getenv("SMTP_FROM") or os.getenv("SMTP_USER") or "").strip(),
    }
