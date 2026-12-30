from app.models.models import Scheme
from app.services.eligibility_service import EligibilityService
from tests.conftest import auth_headers


def test_list_schemes_no_redirect_and_has_ui_fields(client):
    resp = client.get("/api/schemes", follow_redirects=False)
    assert resp.status_code == 200
    schemes = resp.json()
    assert len(schemes) == 4
    first = schemes[0]
    assert {"id", "name", "code", "category", "benefit_amount", "benefits", "ministry"} <= set(first.keys())


def test_all_state_wildcard_and_zero_values(db_session):
    pmuy = db_session.query(Scheme).filter(Scheme.code == "PMUY").first()
    ok, score, reasons, failed = EligibilityService.check_scheme_eligibility(
        scheme_id=pmuy.id,
        annual_income=0,
        state="Telangana",
        caste_category="OBC",
        gender="Male",
        age=45,
        db=db_session,
    )
    assert ok is True
    assert score == 100.0
    assert failed == []

    # Age 0 girl child qualifies for SSY
    ssy = db_session.query(Scheme).filter(Scheme.code == "SSY").first()
    ok_ssy, score_ssy, _, failed_ssy = EligibilityService.check_scheme_eligibility(
        scheme_id=ssy.id,
        annual_income=0,
        state="Kerala",
        caste_category="General",
        gender="Female",
        age=0,
        db=db_session,
    )
    assert ok_ssy is True
    assert score_ssy == 100.0
    assert failed_ssy == []


def test_ramesh_eligibility_check_with_reasons_and_demo_prefill(client, ramesh_user, db_session):
    pm_kisan = db_session.query(Scheme).filter(Scheme.code == "PM_KISAN").first()
    nscs = db_session.query(Scheme).filter(Scheme.code == "NSCS").first()

    # Requires auth
    assert client.post("/api/schemes/check-eligibility", json={"scheme_id": pm_kisan.id, "user_id": ramesh_user.id}).status_code == 401

    r_ok = client.post(
        "/api/schemes/check-eligibility",
        json={"scheme_id": pm_kisan.id, "user_id": ramesh_user.id},
        headers=auth_headers(ramesh_user),
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["eligible"] is True
    assert body["prefillPercentage"] == 85
    assert body["is_demo_data"] is True
    assert any("Telangana" in r for r in body["reasons"])

    r_no = client.post(
        "/api/schemes/check-eligibility",
        json={"scheme_id": nscs.id, "user_id": ramesh_user.id},
        headers=auth_headers(ramesh_user),
    )
    assert r_no.status_code == 200
    assert r_no.json()["eligible"] is False
    assert any("60" in f for f in r_no.json()["failed_criteria"])


def test_scheme_match_idor_blocked(client, ramesh_user, other_user):
    assert client.get(f"/api/schemes/match/user/{ramesh_user.id}").status_code == 401
    r_idor = client.get(f"/api/schemes/match/user/{other_user.id}", headers=auth_headers(ramesh_user))
    assert r_idor.status_code == 403

    r_ok = client.get(f"/api/schemes/match/user/{ramesh_user.id}", headers=auth_headers(ramesh_user))
    assert r_ok.status_code == 200
    assert len(r_ok.json()) >= 2
