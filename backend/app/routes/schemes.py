from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Scheme, User, SchemeApplication
from app.schemas.schemas import (
    SchemeResponse, EligibilityCheckResponse, SchemeApplicationRequest,
    SchemeApplicationResponse, SchemeMatchResponse
)
from app.services.eligibility_service import EligibilityService

router = APIRouter(prefix="/api/schemes", tags=["schemes"])


@router.get("/", response_model=list[SchemeResponse])
def list_schemes(db: Session = Depends(get_db)):
    """List all schemes"""
    schemes = db.query(Scheme).all()
    return schemes


@router.get("/{scheme_id}", response_model=SchemeResponse)
def get_scheme(scheme_id: int, db: Session = Depends(get_db)):
    """Get scheme details"""
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme not found"
        )
    return scheme


@router.get("/search/by-code/{code}", response_model=SchemeResponse)
def get_scheme_by_code(code: str, db: Session = Depends(get_db)):
    """Get scheme by code"""
    scheme = db.query(Scheme).filter(Scheme.code == code).first()
    if not scheme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme not found"
        )
    return scheme


@router.post("/check-eligibility/{scheme_id}", response_model=EligibilityCheckResponse)
def check_eligibility(
    scheme_id: int,
    annual_income: float = Query(None),
    state: str = Query(None),
    caste_category: str = Query(None),
    gender: str = Query(None),
    age: int = Query(None),
    db: Session = Depends(get_db)
):
    """Check eligibility for a specific scheme"""
    is_eligible, score, reasons, failed = EligibilityService.check_scheme_eligibility(
        scheme_id=scheme_id,
        annual_income=annual_income,
        state=state,
        caste_category=caste_category,
        gender=gender,
        age=age,
        db=db
    )
    
    return {
        "is_eligible": is_eligible,
        "eligibility_score": round(score, 2),
        "matching_reasons": reasons,
        "failed_criteria": failed
    }


@router.get("/match/user/{user_id}", response_model=list[SchemeMatchResponse])
def get_matching_schemes(user_id: int, db: Session = Depends(get_db)):
    """Get all matching schemes for a user based on their profile"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Calculate age from DOB if available
    age = None
    if user.dob:
        from datetime import datetime
        dob = datetime.strptime(user.dob, "%Y-%m-%d")
        today = datetime.now()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    
    schemes = EligibilityService.find_matching_schemes(
        annual_income=user.annual_income or 0,
        state=user.state,
        caste_category=user.caste_category,
        gender=user.gender,
        age=age,
        db=db
    )
    
    return schemes


@router.post("/apply/{scheme_id}")
def apply_for_scheme(
    scheme_id: int,
    user_id: int = Query(...),
    form_data: dict = None,
    db: Session = Depends(get_db)
):
    """Apply for a scheme"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme not found"
        )
    
    # Check eligibility
    age = None
    if user.dob:
        from datetime import datetime
        dob = datetime.strptime(user.dob, "%Y-%m-%d")
        today = datetime.now()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    
    is_eligible, score, reasons, failed = EligibilityService.check_scheme_eligibility(
        scheme_id=scheme_id,
        annual_income=user.annual_income or 0,
        state=user.state,
        caste_category=user.caste_category,
        gender=user.gender,
        age=age,
        db=db
    )
    
    # Create application
    application = SchemeApplication(
        user_id=user_id,
        scheme_id=scheme_id,
        status="submitted",
        eligibility_score=score,
        form_data=form_data or {}
    )
    
    db.add(application)
    db.commit()
    db.refresh(application)
    
    return {
        "success": True,
        "application_id": application.id,
        "message": f"Application submitted for {scheme.name}",
        "eligibility_score": score,
        "is_eligible": is_eligible,
        "status": "submitted"
    }
