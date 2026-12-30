from datetime import datetime, timedelta

from app import config
from app.models.models import OTPRecord
from app.security import create_access_token


def test_send_otp_rejects_invalid_phone(client):
    for bad in ("", "123", "abcdefghij", "99999999999"):
        resp = client.post("/api/auth/send-otp", json={"phone": bad})
        assert resp.status_code == 400
        assert "10-digit" in resp.json()["detail"]


def test_send_otp_rejects_malformed_json(client):
    resp = client.post(
        "/api/auth/send-otp",
        content=b"{bad-json",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 400
    assert "Invalid JSON" in resp.json()["detail"]


def test_demo_login_works_only_when_demo_mode_true(client, monkeypatch):
    # DEMO_MODE=false: 123456 must NOT be forced/accepted
    monkeypatch.setattr(config, "DEMO_MODE", False)
    monkeypatch.setattr(config, "MOCK_SMS_RETURN_OTP", False)
    r_send = client.post("/api/auth/send-otp", json={"phone": "9999999999"})
    assert r_send.status_code == 200
    assert "otp" not in r_send.json()
    assert "demo" not in r_send.json()

    r_verify = client.post("/api/auth/verify-otp", json={"phone": "9999999999", "otp": "123456"})
    assert r_verify.status_code == 400
    assert "Invalid OTP" in r_verify.json()["detail"]

    # DEMO_MODE=true: 9999999999 / 123456 succeeds and returns JWT + user
    monkeypatch.setattr(config, "DEMO_MODE", True)
    r_send2 = client.post("/api/auth/send-otp", json={"phone": "9999999999"})
    assert r_send2.status_code == 200
    assert r_send2.json()["demo"] == "Demo OTP: 123456"

    r_verify2 = client.post("/api/auth/verify-otp", json={"phone": "9999999999", "otp": "123456"})
    assert r_verify2.status_code == 200
    data = r_verify2.json()
    assert data["token"]
    assert data["user"]["name"] == "Ramesh Kumar"
    assert data["user"]["phone"] == "9999999999"


def test_wrong_otp_and_lockout(client, demo_mode):
    client.post("/api/auth/send-otp", json={"phone": "9999999999"})
    for expected_left in (4, 3, 2, 1):
        r = client.post("/api/auth/verify-otp", json={"phone": "9999999999", "otp": "000000"})
        assert r.status_code == 400
        assert f"{expected_left} attempt" in r.json()["detail"]

    r_lock = client.post("/api/auth/verify-otp", json={"phone": "9999999999", "otp": "000000"})
    assert r_lock.status_code == 400
    assert "Too many" in r_lock.json()["detail"]

    # Even valid OTP is rejected after lockout
    r_after = client.post("/api/auth/verify-otp", json={"phone": "9999999999", "otp": "123456"})
    assert r_after.status_code == 400
    assert "Too many" in r_after.json()["detail"]


def test_expired_otp_rejected(client, db_session, demo_mode):
    client.post("/api/auth/send-otp", json={"phone": "9999999999"})
    rec = db_session.query(OTPRecord).filter(OTPRecord.phone_number == "9999999999").first()
    rec.expires_at = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()

    r = client.post("/api/auth/verify-otp", json={"phone": "9999999999", "otp": "123456"})
    assert r.status_code == 400
    assert "expired" in r.json()["detail"].lower()


def test_me_and_logout_endpoints(client, demo_mode):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.sig"}).status_code == 401

    client.post("/api/auth/send-otp", json={"phone": "9999999999"})
    token = client.post("/api/auth/verify-otp", json={"phone": "9999999999", "otp": "123456"}).json()["token"]

    r_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r_me.status_code == 200
    assert r_me.json()["user"]["phone"] == "9999999999"

    # Expired JWT returns 401
    expired_token = create_access_token(user_id=1, phone="9999999999", expires_hours=-1)
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}).status_code == 401

    r_logout = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert r_logout.status_code == 200
