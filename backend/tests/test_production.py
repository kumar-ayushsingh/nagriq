import pytest

from app import config
from app.models.models import Scheme
from app.services.otp_service import OTPService
from seed_schemes import SAMPLE_SCHEMES, seed_schemes


def test_normalize_postgres_url():
    assert (
        config.normalize_database_url("postgres://u:p@host:5432/db")
        == "postgresql://u:p@host:5432/db"
    )
    assert config.normalize_database_url("sqlite:///./nagriq.db") == "sqlite:///./nagriq.db"


def test_production_rejects_weak_or_default_jwt_secret(monkeypatch):
    monkeypatch.setattr(config, "IS_PRODUCTION", True)
    monkeypatch.setattr(config, "JWT_SECRET", "nagriq-dev-secret-change-in-production")
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        config.validate_production_config()

    monkeypatch.setattr(config, "JWT_SECRET", "too-short")
    with pytest.raises(RuntimeError, match="32"):
        config.validate_production_config()

    monkeypatch.setattr(config, "JWT_SECRET", "a" * 32)
    config.validate_production_config()


def test_otp_not_logged_or_returned_in_production(db_session, monkeypatch, capsys):
    monkeypatch.setattr(config, "IS_PRODUCTION", True)
    monkeypatch.setattr(config, "DEMO_MODE", False)
    monkeypatch.setattr(config, "MOCK_SMS_RETURN_OTP", True)

    resp = OTPService.send_otp("9876543210", db_session)
    captured = capsys.readouterr().out
    assert "otp" not in resp
    assert "demo" not in resp
    assert "[OTP]" not in captured


def test_seed_schemes_is_idempotent(db_session):
    seed_schemes(db_session)
    first_count = db_session.query(Scheme).count()
    assert first_count == len(SAMPLE_SCHEMES)

    # Second run inserts 0 duplicates
    inserted_again = seed_schemes(db_session)
    assert inserted_again == 0
    assert db_session.query(Scheme).count() == first_count


def test_health_and_single_service_static_routes(client):
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["database"] == "ok"

    # Root and inner SPA route return HTML
    assert client.get("/").status_code == 200
    r_inner = client.get("/dashboard")
    assert r_inner.status_code == 200
    assert "text/html" in r_inner.headers["content-type"]

    # Unknown API routes stay 404 (never fall back to index.html)
    assert client.get("/api/does-not-exist").status_code == 404

    # Path traversal and backend files are blocked
    assert client.get("/backend/nagriq.db").status_code == 403
    assert client.get("/.env.example").status_code == 403
