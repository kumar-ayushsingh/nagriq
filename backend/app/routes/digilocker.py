from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import DigiLockerIntegrationRequest, DigiLockerResponse
from app.services.digilocker_service import DigiLockerService

router = APIRouter(prefix="/api/digilocker", tags=["digilocker"])


@router.post("/link-aadhar")
def link_aadhar(
    aadhar_number: str = Query(...),
    user_id: int = Query(None),
    db: Session = Depends(get_db)
):
    """
    Link Aadhar with DigiLocker and fetch data
    This prefills user information and documents
    """
    # Validate aadhar number
    if not aadhar_number or len(aadhar_number) != 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Aadhar number (must be 12 digits)"
        )
    
    try:
        result = DigiLockerService.integrate_digilocker(
            aadhar_number=aadhar_number,
            user_id=user_id,
            db=db
        )
        
        return {
            "success": True,
            "message": "Aadhar linked successfully",
            "prefilled_data": result["prefilled_data"],
            "land_records": result.get("land_records"),
            "prefill_percentage": result["prefill_percentage"],
            "fields_prefilled": result.get("fields_prefilled", []),
            "fill_time_seconds": 8  # Mock: 8 seconds as mentioned in requirements
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to integrate with DigiLocker: {str(e)}"
        )


@router.get("/aadhar-data/{user_id}")
def get_aadhar_data(user_id: int, db: Session = Depends(get_db)):
    """Get stored Aadhar data for a user"""
    data = DigiLockerService.get_user_digilocker_data(user_id, db)
    
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No DigiLocker data found for this user"
        )
    
    return {
        "success": True,
        "aadhar_data": data["aadhar_data"],
        "land_records": data["land_records"]
    }


@router.get("/mock-aadhar/{aadhar_number}")
def get_mock_aadhar(aadhar_number: str):
    """Get mock Aadhar data (for testing)"""
    data = DigiLockerService.mock_fetch_aadhar_data(aadhar_number)
    return {
        "success": True,
        "aadhar_data": data
    }


@router.get("/mock-land-records/{aadhar_number}")
def get_mock_land_records(aadhar_number: str):
    """Get mock land records (for testing)"""
    data = DigiLockerService.mock_fetch_land_records(aadhar_number)
    return {
        "success": True,
        "land_records": data
    }
