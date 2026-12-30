import logging
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import User
from app.security import get_current_user, serialize_user
from app.services.otp_service import OTPService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["authentication"])


async def _parse_json_body(request: Request) -> dict:
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON request body.",
        )
    if not isinstance(data, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request body must be a JSON object.",
        )
    return data


@router.post("/send-otp")
async def send_otp(request: Request, db: Session = Depends(get_db)):
    """Send OTP to a 10-digit Indian phone number."""
    body = await _parse_json_body(request)
    raw_phone = body.get("phone_number") or body.get("phone") or body.get("phoneNumber")
    try:
        phone_number = OTPService.validate_phone(raw_phone)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    try:
        return OTPService.send_otp(phone_number, db)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Failed to send OTP: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send OTP. Please try again.",
        )


@router.post("/verify-otp")
async def verify_otp(request: Request, db: Session = Depends(get_db)):
    """Verify OTP, create/load user, and return HS256 JWT + user profile."""
    body = await _parse_json_body(request)
    raw_phone = body.get("phone_number") or body.get("phone") or body.get("phoneNumber")
    raw_otp = body.get("otp") or body.get("code")
    try:
        phone_number = OTPService.validate_phone(raw_phone)
        otp = OTPService.validate_otp(raw_otp)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    try:
        result = OTPService.verify_otp(phone_number, otp, db)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Failed to verify OTP: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify OTP. Please try again.",
        )

    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["message"],
        )
    return result


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user for the provided Bearer token."""
    return {"success": True, "user": serialize_user(current_user)}


@router.post("/logout")
def logout():
    """Stateless logout acknowledgement (client clears stored JWT and user)."""
    return {"success": True, "message": "Logged out successfully"}
