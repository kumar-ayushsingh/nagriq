from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import User
from app.security import get_current_user
from app.services.digilocker_service import DEMO_SOURCE_LABEL, DigiLockerService

router = APIRouter(prefix="/api/digilocker", tags=["digilocker"])


@router.post("/link-aadhar")
def link_aadhar(
    aadhar_number: str = Query(...),
    user_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Link mock Aadhaar with DigiLocker for the authenticated user only (demo data)."""
    target_user_id = current_user.id if user_id is None else user_id
    if target_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only link DigiLocker data to your own account.",
        )

    cleaned = aadhar_number.strip()
    if not cleaned.isdigit() or len(cleaned) != 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Aadhaar number (must be exactly 12 digits).",
        )

    try:
        result = DigiLockerService.integrate_digilocker(
            aadhar_number=cleaned,
            user_id=current_user.id,
            db=db,
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Aadhaar number is already linked to another account.",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to integrate with mock DigiLocker: {exc}",
        )

    return {
        "success": True,
        "message": "Aadhaar linked successfully (mock demo data)",
        "prefilled_data": result["prefilled_data"],
        "land_records": result.get("land_records"),
        "prefill_percentage": result["prefill_percentage"],
        "fields_prefilled": result.get("fields_prefilled", []),
        "fill_time_seconds": 8,
        "is_demo_data": True,
        "source": DEMO_SOURCE_LABEL,
    }


@router.get("/aadhar-data/{user_id}")
def get_aadhar_data(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get stored mock Aadhaar data for the authenticated user only."""
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own DigiLocker data.",
        )

    data = DigiLockerService.get_user_digilocker_data(user_id, db)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No DigiLocker data found for this user",
        )

    return {
        "success": True,
        "aadhar_data": data["aadhar_data"],
        "land_records": data["land_records"],
        "is_demo_data": True,
        "source": DEMO_SOURCE_LABEL,
    }


@router.get("/mock-aadhar/{aadhar_number}")
def get_mock_aadhar(aadhar_number: str):
    """Get mock Aadhaar fixture data (demo only, requires 12 digits)."""
    cleaned = aadhar_number.strip()
    if not cleaned.isdigit() or len(cleaned) != 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Aadhaar number (must be exactly 12 digits).",
        )
    data = DigiLockerService.mock_fetch_aadhar_data(cleaned)
    return {"success": True, "aadhar_data": data, "is_demo_data": True}


@router.get("/mock-land-records/{aadhar_number}")
def get_mock_land_records(aadhar_number: str):
    """Get mock land-record fixture data (demo only, requires 12 digits)."""
    cleaned = aadhar_number.strip()
    if not cleaned.isdigit() or len(cleaned) != 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Aadhaar number (must be exactly 12 digits).",
        )
    data = DigiLockerService.mock_fetch_land_records(cleaned)
    return {"success": True, "land_records": data, "is_demo_data": True}
