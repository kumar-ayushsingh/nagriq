from sqlalchemy.orm import Session
from app.models.models import DigiLockerRecord, User
import hashlib
from datetime import datetime


class DigiLockerService:
    @staticmethod
    def mock_fetch_aadhar_data(aadhar_number: str) -> dict:
        """
        Mock Aadhar data from DigiLocker
        In production, this would integrate with actual DigiLocker API
        """
        # Mock data based on aadhar number
        return {
            "aadhar_number": aadhar_number,
            "name": f"Citizen_{aadhar_number[-4:]}",
            "dob": "1990-05-15",
            "gender": "Male",
            "address": {
                "street": "123 Main Street",
                "city": "Bangalore",
                "state": "Karnataka",
                "pincode": "560001"
            },
            "email": f"citizen_{aadhar_number[-4:]}@example.com",
            "phone_number": f"98765{aadhar_number[-5:]}"
        }
    
    @staticmethod
    def mock_fetch_land_records(aadhar_number: str) -> dict:
        """
        Mock land records from DigiLocker
        Returns land/agricultural property details
        """
        return {
            "aadhar_number": aadhar_number,
            "properties": [
                {
                    "property_id": f"LAND_{aadhar_number[-6:]}",
                    "type": "Agricultural Land",
                    "survey_number": "123",
                    "district": "Bangalore Rural",
                    "state": "Karnataka",
                    "area_in_hectares": 2.5,
                    "ownership_percentage": 100,
                    "is_irrigated": True
                }
            ],
            "total_land_area": 2.5,
            "is_landless": False
        }
    
    @staticmethod
    def integrate_digilocker(aadhar_number: str, user_id: int = None, db: Session = None) -> dict:
        """
        Fetch data from DigiLocker and store in database
        Returns prefilled data
        """
        # Check if already exists
        existing = db.query(DigiLockerRecord).filter(
            DigiLockerRecord.aadhar_number == aadhar_number
        ).first()
        
        if existing:
            return {
                "prefilled_data": existing.aadhar_data,
                "land_records": existing.land_records,
                "prefill_percentage": 85
            }
        
        # Fetch from mock DigiLocker
        aadhar_data = DigiLockerService.mock_fetch_aadhar_data(aadhar_number)
        land_records = DigiLockerService.mock_fetch_land_records(aadhar_number)
        
        # Store in database
        digilocker_record = DigiLockerRecord(
            user_id=user_id,
            aadhar_number=aadhar_number,
            aadhar_data=aadhar_data,
            land_records=land_records,
            created_at=datetime.utcnow()
        )
        
        db.add(digilocker_record)
        
        # Update user with DigiLocker data
        if user_id:
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user.aadhar_number = aadhar_number
                user.name = aadhar_data.get("name")
                user.dob = aadhar_data.get("dob")
                user.gender = aadhar_data.get("gender")
                user.email = aadhar_data.get("email")
        
        db.commit()
        
        return {
            "prefilled_data": aadhar_data,
            "land_records": land_records,
            "prefill_percentage": 85,
            "fields_prefilled": [
                "name", "date_of_birth", "gender", "address",
                "email", "phone_number", "land_details"
            ]
        }
    
    @staticmethod
    def get_user_digilocker_data(user_id: int, db: Session) -> dict:
        """Get stored DigiLocker data for a user"""
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.aadhar_number:
            return None
        
        record = db.query(DigiLockerRecord).filter(
            DigiLockerRecord.aadhar_number == user.aadhar_number
        ).first()
        
        if record:
            return {
                "aadhar_data": record.aadhar_data,
                "land_records": record.land_records
            }
        
        return None
