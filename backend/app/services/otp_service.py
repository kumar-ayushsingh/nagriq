import random
import string
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import OTPRecord, User


class OTPService:
    @staticmethod
    def generate_otp(length: int = 6) -> str:
        """Generate a random OTP"""
        return ''.join(random.choices(string.digits, k=length))
    
    @staticmethod
    def send_otp(phone_number: str, db: Session) -> dict:
        """
        Simulate sending OTP via SMS
        In production, integrate with AWS SNS, Twilio, or similar
        """
        otp = OTPService.generate_otp()
        expires_at = datetime.utcnow() + timedelta(minutes=10)
        
        # Check if user exists
        user = db.query(User).filter(User.phone_number == phone_number).first()
        user_id = user.id if user else None
        
        # Create OTP record
        otp_record = OTPRecord(
            phone_number=phone_number,
            otp=otp,
            expires_at=expires_at,
            user_id=user_id
        )
        db.add(otp_record)
        db.commit()
        db.refresh(otp_record)
        
        # Log the OTP (for development/testing)
        print(f"OTP for {phone_number}: {otp}")
        
        return {
            "success": True,
            "message": f"OTP sent to {phone_number}",
            "otp": otp,  # In production, don't return this!
            "expires_in_minutes": 10
        }
    
    @staticmethod
    def verify_otp(phone_number: str, otp: str, db: Session) -> dict:
        """Verify the OTP"""
        otp_record = db.query(OTPRecord).filter(
            OTPRecord.phone_number == phone_number,
            OTPRecord.otp == otp,
            OTPRecord.is_verified == False
        ).order_by(OTPRecord.created_at.desc()).first()
        
        if not otp_record:
            return {
                "success": False,
                "message": "Invalid OTP"
            }
        
        if datetime.utcnow() > otp_record.expires_at:
            return {
                "success": False,
                "message": "OTP expired"
            }
        
        otp_record.attempts += 1
        if otp_record.attempts > 5:
            return {
                "success": False,
                "message": "Too many attempts. Please request a new OTP"
            }
        
        # Mark OTP as verified
        otp_record.is_verified = True
        
        # Mark user as verified
        if otp_record.user_id:
            user = db.query(User).filter(User.id == otp_record.user_id).first()
            if user:
                user.is_verified = True
        
        db.commit()
        
        return {
            "success": True,
            "message": "OTP verified successfully",
            "user_id": otp_record.user_id
        }
