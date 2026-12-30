import json

from app.models.models import Scheme
from tests.conftest import auth_headers


def test_application_submit_and_timeline(client, ramesh_user, db_session):
    pm_kisan = db_session.query(Scheme).filter(Scheme.code == "PM_KISAN").first()

    # Unauthenticated blocked
    assert client.get(f"/api/applications?user_id={ramesh_user.id}").status_code == 401
    assert client.post("/api/applications", json={"scheme_id": pm_kisan.id, "user_id": ramesh_user.id}).status_code == 401

    r_create = client.post(
        "/api/applications",
        json={"user_id": ramesh_user.id, "scheme_id": pm_kisan.id, "scheme_name": pm_kisan.name},
        headers=auth_headers(ramesh_user),
    )
    assert r_create.status_code == 200
    app_data = r_create.json()
    assert app_data["external_ref_id"].startswith("NGQ-DEMO-")
    assert app_data["status"] == "submitted"
    assert app_data["is_demo_data"] is True
    assert app_data["digilocker_data"]["is_demo_data"] is True

    timeline = json.loads(app_data["timeline_json"])
    assert [s["step"] for s in timeline] == ["Submitted", "Verified", "Under Review", "Approved", "Disbursed"]
    assert timeline[0]["completed"] is True
    assert timeline[1]["completed"] is False

    r_list = client.get(f"/api/applications?user_id={ramesh_user.id}", headers=auth_headers(ramesh_user))
    assert r_list.status_code == 200
    assert len(r_list.json()) == 1


def test_idor_blocked_across_applications_users_digilocker_and_chat(client, ramesh_user, other_user, db_session):
    pm_kisan = db_session.query(Scheme).filter(Scheme.code == "PM_KISAN").first()

    # Sita creates an application
    r_sita = client.post(
        "/api/applications",
        json={"user_id": other_user.id, "scheme_id": pm_kisan.id},
        headers=auth_headers(other_user),
    )
    assert r_sita.status_code == 200

    # Ramesh CANNOT read or create applications for Sita
    assert client.get(f"/api/applications?user_id={other_user.id}", headers=auth_headers(ramesh_user)).status_code == 403
    assert client.post(
        "/api/applications",
        json={"user_id": other_user.id, "scheme_id": pm_kisan.id},
        headers=auth_headers(ramesh_user),
    ).status_code == 403

    # Ramesh CANNOT check eligibility or apply on behalf of Sita
    assert client.post(
        "/api/schemes/check-eligibility",
        json={"scheme_id": pm_kisan.id, "user_id": other_user.id},
        headers=auth_headers(ramesh_user),
    ).status_code == 403
    assert client.post(
        f"/api/schemes/apply/{pm_kisan.id}?user_id={other_user.id}",
        headers=auth_headers(ramesh_user),
    ).status_code == 403

    # Ramesh CANNOT read/edit Sita's profile or lookup by phone
    assert client.get(f"/api/users/profile/{other_user.id}", headers=auth_headers(ramesh_user)).status_code == 403
    assert client.put(
        f"/api/users/profile/{other_user.id}",
        json={"name": "Hacked"},
        headers=auth_headers(ramesh_user),
    ).status_code == 403
    assert client.get(f"/api/users/by-phone/{other_user.phone_number}", headers=auth_headers(ramesh_user)).status_code == 403

    # Ramesh CANNOT access/link Sita's DigiLocker or chat as Sita
    assert client.get(f"/api/digilocker/aadhar-data/{other_user.id}", headers=auth_headers(ramesh_user)).status_code == 403
    assert client.post(
        f"/api/digilocker/link-aadhar?aadhar_number=123456789012&user_id={other_user.id}",
        headers=auth_headers(ramesh_user),
    ).status_code == 403
    assert client.post(
        "/api/chat",
        json={"user_id": other_user.id, "message": "status", "language": "en"},
        headers=auth_headers(ramesh_user),
    ).status_code == 403


def test_digilocker_validation_and_duplicate_aadhaar_409(client, ramesh_user, other_user):
    # Reject non-numeric Aadhaar
    r_bad = client.post(
        f"/api/digilocker/link-aadhar?aadhar_number=abcdefghijkl&user_id={ramesh_user.id}",
        headers=auth_headers(ramesh_user),
    )
    assert r_bad.status_code == 400

    # Valid mock link for Ramesh
    r_ok = client.post(
        f"/api/digilocker/link-aadhar?aadhar_number=999911112222&user_id={ramesh_user.id}",
        headers=auth_headers(ramesh_user),
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["is_demo_data"] is True

    # Assigning same Aadhaar to Sita via profile update returns 409 (not 500)
    r_dup = client.put(
        f"/api/users/profile/{other_user.id}",
        json={"aadhar_number": "999911112222"},
        headers=auth_headers(other_user),
    )
    assert r_dup.status_code == 409
