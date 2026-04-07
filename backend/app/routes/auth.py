from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import OTPRequest, OTPVerifyRequest
from app.services.otp_service import OTPService
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/send-otp")
def send_otp(request: OTPRequest, db: Session = Depends(get_db)):
    """Send OTP to phone number"""
    logger.info(f"Received OTP request: {request}")
    logger.info(f"Phone number: {request.phone_number}")
    
    if not request.phone_number or len(request.phone_number) < 10:
        logger.warning(f"Invalid phone number: {request.phone_number}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid phone number"
        )
    
    try:
        result = OTPService.send_otp(request.phone_number, db)
        logger.info(f"OTP sent successfully to {request.phone_number}")
        return result
    except Exception as e:
        logger.error(f"Failed to send OTP: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send OTP: {str(e)}"
        )


@router.post("/verify-otp")
def verify_otp(request: OTPVerifyRequest, db: Session = Depends(get_db)):
    """Verify OTP and create/authenticate user"""
    logger.info(f"Received OTP verification request for: {request.phone_number}")
    result = OTPService.verify_otp(request.phone_number, request.otp, db)
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["message"]
        )
    
    return result
