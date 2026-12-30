from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Scheme, SchemeApplication, User
from app.schemas.schemas import (
    EligibilityCheckResponse,
    SchemeMatchResponse,
    SchemeResponse,
)
from app.security import get_current_user
from app.services.digilocker_service import DEMO_SOURCE_LABEL, DigiLockerService
from app.services.eligibility_service import EligibilityService

router = APIRouter(prefix="/api/schemes", tags=["schemes"])

_CATEGORY_MAP = {
    "PM_KISAN": "agriculture",
    "PMFBY": "agriculture",
    "KCC": "finance",
    "PMUY": "energy",
    "PMAY": "housing",
    "SSY": "education",
    "NSCS": "health",
    "PMSYM": "employment",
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


def _serialize_scheme(scheme: Scheme) -> dict:
    return {
        "id": scheme.id,
        "name": scheme.name,
        "code": scheme.code,
        "description": scheme.description,
        "ministry": scheme.ministry,
        "min_income": scheme.min_income,
        "max_income": scheme.max_income,
        "required_documents": scheme.required_documents or [],
        "benefits": scheme.benefits,
        "benefit_amount": scheme.benefits,
        "category": _CATEGORY_MAP.get(scheme.code, "general"),
        "link": scheme.application_url,
    }


class SchemeEligibilityBody(BaseModel):
    scheme_id: int
    user_id: int | None = None


@router.get("", response_model=list[SchemeResponse], include_in_schema=False)
@router.get("/", response_model=list[SchemeResponse])
def list_schemes(db: Session = Depends(get_db)):
    """List all schemes (public catalog, no trailing-slash redirect)."""
    return [_serialize_scheme(s) for s in db.query(Scheme).all()]


@router.post("/check-eligibility")
def check_eligibility_body(
    body: SchemeEligibilityBody,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Check eligibility for the authenticated user and a scheme."""
    target_user_id = current_user.id if body.user_id is None else body.user_id
    if target_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only check eligibility for your own profile.",
        )

    scheme = db.query(Scheme).filter(Scheme.id == body.scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found")

    age = _calculate_age(current_user.dob)
    is_eligible, score, matching, failed = EligibilityService.check_scheme_eligibility(
        scheme_id=scheme.id,
        annual_income=current_user.annual_income,
        state=current_user.state,
        caste_category=current_user.caste_category,
        gender=current_user.gender,
        age=age,
        db=db,
    )

    reasons = [f"Matched: {r}" for r in matching] + [f"Not met: {f}" for f in failed]
    prefill_pct = 85 if (current_user.name and current_user.dob and current_user.gender and current_user.state) else 45

    return {
        "eligible": is_eligible,
        "is_eligible": is_eligible,
        "eligibility_score": round(score, 2),
        "reasons": reasons,
        "matching_reasons": matching,
        "failed_criteria": failed,
        "prefillPercentage": prefill_pct,
        "prefill_percentage": prefill_pct,
        "is_demo_data": True,
        "source": DEMO_SOURCE_LABEL,
    }


@router.get("/search/by-code/{code}", response_model=SchemeResponse)
def get_scheme_by_code(code: str, db: Session = Depends(get_db)):
    """Get scheme by code (public catalog)."""
    scheme = db.query(Scheme).filter(Scheme.code == code).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found")
    return _serialize_scheme(scheme)


@router.get("/match/user/{user_id}", response_model=list[SchemeMatchResponse])
def get_matching_schemes(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all matching schemes for the authenticated user only."""
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view scheme matches for your own profile.",
        )

    age = _calculate_age(current_user.dob)
    return EligibilityService.find_matching_schemes(
        annual_income=current_user.annual_income,
        state=current_user.state,
        caste_category=current_user.caste_category,
        gender=current_user.gender,
        age=age,
        db=db,
    )


@router.get("/{scheme_id}", response_model=SchemeResponse)
def get_scheme(scheme_id: int, db: Session = Depends(get_db)):
    """Get scheme details (public catalog)."""
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found")
    return _serialize_scheme(scheme)


@router.post("/check-eligibility/{scheme_id}", response_model=EligibilityCheckResponse)
def check_eligibility(
    scheme_id: int,
    annual_income: float = Query(None),
    state: str = Query(None),
    caste_category: str = Query(None),
    gender: str = Query(None),
    age: int = Query(None),
    db: Session = Depends(get_db),
):
    """Check eligibility anonymously using supplied query parameters."""
    is_eligible, score, reasons, failed = EligibilityService.check_scheme_eligibility(
        scheme_id=scheme_id,
        annual_income=annual_income,
        state=state,
        caste_category=caste_category,
        gender=gender,
        age=age,
        db=db,
    )
    return {
        "is_eligible": is_eligible,
        "eligibility_score": round(score, 2),
        "matching_reasons": reasons,
        "failed_criteria": failed,
    }


@router.post("/apply/{scheme_id}")
def apply_for_scheme(
    scheme_id: int,
    user_id: int | None = Query(default=None),
    form_data: dict | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Apply for a scheme as the authenticated user only (mock DigiLocker auto-fill)."""
    target_user_id = current_user.id if user_id is None else user_id
    if target_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only submit applications for your own account.",
        )

    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found")

    age = _calculate_age(current_user.dob)
    is_eligible, score, _, _ = EligibilityService.check_scheme_eligibility(
        scheme_id=scheme_id,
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

    application = SchemeApplication(
        user_id=current_user.id,
        scheme_id=scheme_id,
        status="submitted",
        eligibility_score=round(score, 2),
        form_data=form_data or {},
        digilocker_data=digilocker_data,
    )
    db.add(application)
    db.commit()
    db.refresh(application)

    return {
        "success": True,
        "application_id": application.id,
        "message": f"Application submitted for {scheme.name} (demo data)",
        "eligibility_score": round(score, 2),
        "is_eligible": is_eligible,
        "status": "submitted",
        "digilocker_data": digilocker_data,
        "is_demo_data": True,
    }
