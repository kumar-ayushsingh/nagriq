from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import DigiLockerRecord, User


DEMO_SOURCE_LABEL = "Mock DigiLocker (Demo Data)"
DEFAULT_FIELDS_PREFILLED = [
    "name",
    "date_of_birth",
    "gender",
    "address",
    "email",
    "phone_number",
    "land_details",
]


class DigiLockerService:
    @staticmethod
    def mock_fetch_aadhar_data(aadhar_number: str, user: User = None) -> dict:
        """
        Mock Aadhaar data from DigiLocker (DEMO DATA ONLY — no real UIDAI call).
        Uses existing user profile attributes when available so demo auto-fill stays consistent.
        """
        state = (user.state if user and user.state else "Telangana")
        district = (user.district if user and user.district else "Warangal")
        return {
            "aadhar_number": aadhar_number,
            "name": (user.name if user and user.name else f"Citizen_{aadhar_number[-4:]}"),
            "dob": (user.dob if user and user.dob else "1981-05-15"),
            "gender": (user.gender if user and user.gender else "Male"),
            "address": {
                "street": "123 Demo Village Road",
                "city": district,
                "district": district,
                "state": state,
                "pincode": "506001" if state.lower() == "telangana" else "560001",
            },
            "email": (user.email if user and user.email else f"demo_{aadhar_number[-4:]}@nagriq.demo"),
            "phone_number": (user.phone_number if user and user.phone_number else f"98765{aadhar_number[-5:]}"),
            "is_demo_data": True,
            "source": DEMO_SOURCE_LABEL,
        }

    @staticmethod
    def mock_fetch_land_records(aadhar_number: str, user: User = None) -> dict:
        """
        Mock land records from DigiLocker (DEMO DATA ONLY — no real land-record portal call).
        """
        state = (user.state if user and user.state else "Telangana")
        district = (user.district if user and user.district else "Warangal")
        return {
            "aadhar_number": aadhar_number,
            "properties": [
                {
                    "property_id": f"LAND_DEMO_{aadhar_number[-6:]}",
                    "type": "Agricultural Land",
                    "survey_number": "123/A",
                    "district": district,
                    "state": state,
                    "area_in_hectares": 2.5,
                    "ownership_percentage": 100,
                    "is_irrigated": True,
                }
            ],
            "total_land_area": 2.5,
            "is_landless": False,
            "is_demo_data": True,
            "source": DEMO_SOURCE_LABEL,
        }

    @staticmethod
    def integrate_digilocker(aadhar_number: str, user_id: int = None, db: Session = None) -> dict:
        """Fetch mock DigiLocker data, persist in SQLite, and return prefilled summary."""
        user = db.query(User).filter(User.id == user_id).first() if user_id else None

        existing = db.query(DigiLockerRecord).filter(
            DigiLockerRecord.aadhar_number == aadhar_number
        ).first()
        if existing:
            if user and not user.aadhar_number:
                user.aadhar_number = aadhar_number
                db.commit()
            return {
                "prefilled_data": existing.aadhar_data,
                "land_records": existing.land_records,
                "prefill_percentage": 85,
                "fields_prefilled": DEFAULT_FIELDS_PREFILLED,
                "is_demo_data": True,
                "source": DEMO_SOURCE_LABEL,
            }

        aadhar_data = DigiLockerService.mock_fetch_aadhar_data(aadhar_number, user=user)
        land_records = DigiLockerService.mock_fetch_land_records(aadhar_number, user=user)

        digilocker_record = DigiLockerRecord(
            user_id=user_id,
            aadhar_number=aadhar_number,
            aadhar_data=aadhar_data,
            land_records=land_records,
            created_at=datetime.utcnow(),
        )
        db.add(digilocker_record)

        if user:
            user.aadhar_number = user.aadhar_number or aadhar_number
            user.name = user.name or aadhar_data.get("name")
            user.dob = user.dob or aadhar_data.get("dob")
            user.gender = user.gender or aadhar_data.get("gender")
            user.email = user.email or aadhar_data.get("email")

        db.commit()

        return {
            "prefilled_data": aadhar_data,
            "land_records": land_records,
            "prefill_percentage": 85,
            "fields_prefilled": DEFAULT_FIELDS_PREFILLED,
            "is_demo_data": True,
            "source": DEMO_SOURCE_LABEL,
        }

    @staticmethod
    def get_user_digilocker_data(user_id: int, db: Session) -> dict:
        """Get stored mock DigiLocker data for a user."""
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return None

        if user.aadhar_number:
            record = db.query(DigiLockerRecord).filter(
                DigiLockerRecord.aadhar_number == user.aadhar_number
            ).first()
            if record:
                return {
                    "aadhar_data": record.aadhar_data,
                    "land_records": record.land_records,
                    "is_demo_data": True,
                    "source": DEMO_SOURCE_LABEL,
                }
        return None

    @staticmethod
    def build_demo_autofill_for_user(user: User) -> dict:
        """Return mock DigiLocker auto-fill snapshot for an application (clearly labelled demo)."""
        suffix = f"{user.id:04d}" if user and user.id else "0001"
        synthetic_aadhar = f"99990000{suffix}"
        return {
            "aadhar_data": DigiLockerService.mock_fetch_aadhar_data(synthetic_aadhar, user=user),
            "land_records": DigiLockerService.mock_fetch_land_records(synthetic_aadhar, user=user),
            "prefill_percentage": 85,
            "fields_prefilled": DEFAULT_FIELDS_PREFILLED,
            "is_demo_data": True,
            "source": DEMO_SOURCE_LABEL,
        }
