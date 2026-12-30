import logging
import random
import re
import string
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app import config
from app.models.models import OTPRecord, User
from app.security import create_access_token, serialize_user

logger = logging.getLogger(__name__)

_PHONE_RE = re.compile(r"^[0-9]{10}$")
_OTP_RE = re.compile(r"^[0-9]{6}$")


class OTPService:
    @staticmethod
    def validate_phone(phone_number: str) -> str:
        phone = str(phone_number or "").strip()
        if not _PHONE_RE.match(phone):
            raise ValueError("Please enter a valid 10-digit phone number.")
        return phone

    @staticmethod
    def validate_otp(otp: str) -> str:
        code = str(otp or "").strip()
        if not _OTP_RE.match(code):
            raise ValueError("Please enter a valid 6-digit OTP.")
        return code

    @staticmethod
    def generate_otp(length: int = 6) -> str:
        """Generate a random numeric OTP."""
        return "".join(random.choices(string.digits, k=length))

    @staticmethod
    def _is_demo_login(phone_number: str) -> bool:
        return config.DEMO_MODE and phone_number == config.DEMO_PHONE

    @staticmethod
    def send_otp(phone_number: str, db: Session) -> dict:
        """Generate, store, and simulate sending an OTP (never logs raw OTP in production)."""
        is_demo = OTPService._is_demo_login(phone_number)
        otp = config.DEMO_OTP if is_demo else OTPService.generate_otp()
        expires_at = datetime.utcnow() + timedelta(minutes=config.OTP_EXPIRE_MINUTES)

        # Invalidate previous unverified OTPs for this phone so only the newest is active
        db.query(OTPRecord).filter(
            OTPRecord.phone_number == phone_number,
            OTPRecord.is_verified.is_(False),
        ).update({"is_verified": True}, synchronize_session=False)

        user = db.query(User).filter(User.phone_number == phone_number).first()
        otp_record = OTPRecord(
            phone_number=phone_number,
            otp=otp,
            expires_at=expires_at,
            attempts=0,
            user_id=user.id if user else None,
        )
        db.add(otp_record)
        db.commit()
        db.refresh(otp_record)

        masked = f"******{phone_number[-4:]}"
        if config.IS_PRODUCTION:
            # Never log raw OTP values in production
            logger.info(f"Mock SMS OTP issued for {masked} (expires in {config.OTP_EXPIRE_MINUTES} min, demo={is_demo})")
        else:
            label = "DEMO OTP" if is_demo else "OTP"
            print(f"[{label}] {masked}: {otp} (expires in {config.OTP_EXPIRE_MINUTES} min)", flush=True)

        response = {
            "success": True,
            "message": f"OTP sent to +91 {phone_number}",
            "expires_in_minutes": config.OTP_EXPIRE_MINUTES,
        }
        if is_demo:
            response["demo"] = f"Demo OTP: {config.DEMO_OTP}"
            if not config.IS_PRODUCTION:
                response["otp"] = config.DEMO_OTP
        elif config.MOCK_SMS_RETURN_OTP and not config.IS_PRODUCTION:
            response["demo"] = f"Mock SMS OTP: {otp}"
            response["otp"] = otp
        return response

    @staticmethod
    def _get_or_create_user(phone_number: str, db: Session) -> User:
        user = db.query(User).filter(User.phone_number == phone_number).first()
        if user:
            user.is_verified = True
            return user

        if OTPService._is_demo_login(phone_number):
            # Dedicated fake test account for demo mode only
            user = User(
                phone_number=config.DEMO_PHONE,
                name="Ramesh Kumar",
                state="Telangana",
                district="Warangal",
                annual_income=80000,
                caste_category="OBC",
                gender="Male",
                dob="1981-05-15",
                is_verified=True,
            )
        else:
            user = User(
                phone_number=phone_number,
                name=f"Citizen {phone_number[-4:]}",
                state="",
                district="",
                is_verified=True,
            )
        db.add(user)
        db.flush()
        return user

    @staticmethod
    def verify_otp(phone_number: str, otp: str, db: Session) -> dict:
        """Verify latest active OTP, enforce expiry & max attempts, issue HS256 JWT."""
        otp_record = (
            db.query(OTPRecord)
            .filter(
                OTPRecord.phone_number == phone_number,
                OTPRecord.is_verified.is_(False),
            )
            .order_by(OTPRecord.created_at.desc(), OTPRecord.id.desc())
            .first()
        )

        if not otp_record:
            return {
                "success": False,
                "message": "No active OTP found for this number. Please request a new OTP.",
            }

        if datetime.utcnow() > otp_record.expires_at:
            otp_record.is_verified = True
            db.commit()
            return {
                "success": False,
                "message": "OTP has expired. Please request a new OTP.",
            }

        if otp_record.attempts >= config.OTP_MAX_ATTEMPTS:
            return {
                "success": False,
                "message": "Too many incorrect attempts. Please request a new OTP.",
            }

        if otp_record.otp != otp:
            otp_record.attempts += 1
            remaining = max(0, config.OTP_MAX_ATTEMPTS - otp_record.attempts)
            db.commit()
            if remaining == 0:
                return {
                    "success": False,
                    "message": "Too many incorrect attempts. Please request a new OTP.",
                }
            return {
                "success": False,
                "message": f"Invalid OTP. {remaining} attempt(s) remaining.",
            }

        otp_record.is_verified = True
        user = OTPService._get_or_create_user(phone_number, db)
        otp_record.user_id = user.id
        db.commit()
        db.refresh(user)

        token = create_access_token(user_id=user.id, phone=user.phone_number, name=user.name)
        return {
            "success": True,
            "message": "OTP verified successfully",
            "token": token,
            "token_type": "bearer",
            "user_id": user.id,
            "user": serialize_user(user),
        }
