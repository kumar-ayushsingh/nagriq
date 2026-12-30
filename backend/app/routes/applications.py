import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Scheme, SchemeApplication, User
from app.security import get_current_user
from app.services.digilocker_service import DigiLockerService
from app.services.eligibility_service import EligibilityService

router = APIRouter(prefix="/api/applications", tags=["applications"])

_TIMELINE_STEPS = ["Submitted", "Verified", "Under Review", "Approved", "Disbursed"]
_STATUS_TO_INDEX = {
    "submitted": 0,
    "verified": 1,
    "under_review": 2,
    "approved": 3,
    "disbursed": 4,
}


def _calculate_age(dob_str: str | None) -> int | None:
    if not dob_str:
        return None
    try:
        dob = datetime.strptime(dob_str.strip(), "%Y-%m-%d")
        today = datetime.now()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    except ValueError:
        return None


def _build_timeline(app_status: str, submitted_at: datetime) -> list[dict]:
    current_idx = _STATUS_TO_INDEX.get(app_status, 0)
    iso_date = submitted_at.isoformat() if submitted_at else datetime.utcnow().isoformat()
    return [
        {
            "step": step,
            "completed": idx <= current_idx,
            "date": iso_date if idx <= current_idx else None,
        }
        for idx, step in enumerate(_TIMELINE_STEPS)
    ]


def _serialize_application(app: SchemeApplication, scheme: Scheme | None) -> dict:
    form_data = app.form_data if isinstance(app.form_data, dict) else {}
    submitted_at = app.submitted_at or datetime.utcnow()
    scheme_name = form_data.get("scheme_name") or (scheme.name if scheme else f"Scheme #{app.scheme_id}")
    external_ref_id = form_data.get("external_ref_id") or f"NGQ-DEMO-{app.id:04d}"
    timeline = form_data.get("timeline") or _build_timeline(app.status, submitted_at)
    return {
        "id": app.id,
        "user_id": app.user_id,
        "scheme_id": app.scheme_id,
        "scheme_name": scheme_name,
        "external_ref_id": external_ref_id,
        "status": app.status,
        "eligibility_score": app.eligibility_score,
        "submitted_at": submitted_at.isoformat(),
        "timeline_json": json.dumps(timeline),
        "digilocker_data": app.digilocker_data,
        "is_demo_data": True,
    }


class ApplicationCreateBody(BaseModel):
    user_id: int | None = None
    scheme_id: int
    scheme_name: str | None = None
    form_data: dict | None = None


@router.get("", include_in_schema=False)
@router.get("/")
def list_applications(
    user_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List applications with status timeline for the authenticated user only."""
    target_user_id = current_user.id if user_id is None else user_id
    if target_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own applications.",
        )

    apps = (
        db.query(SchemeApplication)
        .filter(SchemeApplication.user_id == target_user_id)
        .order_by(SchemeApplication.submitted_at.desc(), SchemeApplication.id.desc())
        .all()
    )
    scheme_ids = {a.scheme_id for a in apps}
    schemes = (
        {s.id: s for s in db.query(Scheme).filter(Scheme.id.in_(scheme_ids)).all()}
        if scheme_ids
        else {}
    )
    return [_serialize_application(a, schemes.get(a.scheme_id)) for a in apps]


@router.post("")
@router.post("/", include_in_schema=False)
def create_application(
    body: ApplicationCreateBody,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit a scheme application for the authenticated user only."""
    target_user_id = current_user.id if body.user_id is None else body.user_id
    if target_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only submit applications for your own account.",
        )

    scheme = db.query(Scheme).filter(Scheme.id == body.scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found")

    age = _calculate_age(current_user.dob)
    _, score, _, _ = EligibilityService.check_scheme_eligibility(
        scheme_id=scheme.id,
        annual_income=current_user.annual_income,
        state=current_user.state,
        caste_category=current_user.caste_category,
        gender=current_user.gender,
        age=age,
        db=db,
    )

    digilocker_data = (
        DigiLockerService.get_user_digilocker_data(current_user.id, db)
        or DigiLockerService.build_demo_autofill_for_user(current_user)
    )

    now = datetime.utcnow()
    timeline = _build_timeline("submitted", now)
    stored_form_data = dict(body.form_data or {})
    stored_form_data["scheme_name"] = body.scheme_name or scheme.name
    stored_form_data["timeline"] = timeline

    app = SchemeApplication(
        user_id=current_user.id,
        scheme_id=scheme.id,
        status="submitted",
        eligibility_score=round(score, 2),
        submitted_at=now,
        form_data=stored_form_data,
        digilocker_data=digilocker_data,
    )
    db.add(app)
    db.flush()
    stored_form_data["external_ref_id"] = f"NGQ-DEMO-{app.id:04d}"
    app.form_data = dict(stored_form_data)
    db.commit()
    db.refresh(app)

    return _serialize_application(app, scheme)
