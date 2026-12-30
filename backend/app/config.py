import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


def _load_env_file(path: Path) -> None:
    """Minimal stdlib .env loader (does not override existing environment variables)."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_BACKEND_DIR = Path(__file__).resolve().parent.parent
_REPO_ROOT = _BACKEND_DIR.parent
_load_env_file(_BACKEND_DIR / ".env")
_load_env_file(_REPO_ROOT / ".env")


def _get_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


ENV: str = os.getenv("ENV", "development").strip().lower()
IS_PRODUCTION: bool = ENV == "production"


def normalize_database_url(url: str) -> str:
    """Normalize Render/Heroku postgres:// URLs to SQLAlchemy 2.x postgresql:// format."""
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    return url


DATABASE_URL: str = normalize_database_url(os.getenv("DATABASE_URL", "sqlite:///./nagriq.db"))

DEMO_MODE: bool = _get_bool("DEMO_MODE", False)
DEMO_PHONE: str = "9999999999"
DEMO_OTP: str = "123456"

OTP_EXPIRE_MINUTES: int = int(os.getenv("OTP_EXPIRE_MINUTES", "5"))
OTP_MAX_ATTEMPTS: int = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))
# Never return non-demo raw OTPs in production.
MOCK_SMS_RETURN_OTP: bool = _get_bool("MOCK_SMS_RETURN_OTP", False) and not IS_PRODUCTION

_DEFAULT_JWT_SECRET = "nagriq-dev-secret-change-in-production"
JWT_SECRET: str = os.getenv("JWT_SECRET", _DEFAULT_JWT_SECRET)
JWT_EXPIRE_HOURS: int = int(os.getenv("JWT_EXPIRE_HOURS", "24"))


def validate_production_config() -> None:
    """Fail fast on insecure configuration when ENV=production."""
    if not IS_PRODUCTION:
        if JWT_SECRET == _DEFAULT_JWT_SECRET:
            logger.warning("Using default development JWT_SECRET. Set JWT_SECRET env var in production.")
        return

    if not JWT_SECRET or JWT_SECRET == _DEFAULT_JWT_SECRET or len(JWT_SECRET) < 32:
        raise RuntimeError(
            "Insecure production config: JWT_SECRET must be set to a unique value of at least 32 characters when ENV=production."
        )


_raw_cors = os.getenv("CORS_ORIGINS")
if _raw_cors is None:
    # Single-service production serves frontend + API on the same origin (no CORS needed).
    CORS_ORIGINS: list[str] = [] if IS_PRODUCTION else [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
else:
    CORS_ORIGINS = [
        origin.strip()
        for origin in _raw_cors.split(",")
        if origin.strip() and origin.strip() != "*"
    ]
