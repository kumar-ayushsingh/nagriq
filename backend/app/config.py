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


DEMO_MODE: bool = _get_bool("DEMO_MODE", False)
DEMO_PHONE: str = "9999999999"
DEMO_OTP: str = "123456"

OTP_EXPIRE_MINUTES: int = int(os.getenv("OTP_EXPIRE_MINUTES", "5"))
OTP_MAX_ATTEMPTS: int = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))
# Only return raw OTP in API responses when DEMO_MODE=true or explicitly opted in.
MOCK_SMS_RETURN_OTP: bool = _get_bool("MOCK_SMS_RETURN_OTP", False)

_DEFAULT_JWT_SECRET = "nagriq-dev-secret-change-in-production"
JWT_SECRET: str = os.getenv("JWT_SECRET", _DEFAULT_JWT_SECRET)
if JWT_SECRET == _DEFAULT_JWT_SECRET:
    logger.warning("Using default development JWT_SECRET. Set JWT_SECRET env var in production.")

JWT_EXPIRE_HOURS: int = int(os.getenv("JWT_EXPIRE_HOURS", "24"))

_DEFAULT_CORS = "http://localhost:8000,http://127.0.0.1:8000,http://localhost:3000,http://127.0.0.1:3000"
CORS_ORIGINS: list[str] = [
    origin.strip() for origin in os.getenv("CORS_ORIGINS", _DEFAULT_CORS).split(",") if origin.strip()
]
