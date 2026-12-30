from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class OTPRequest(BaseModel):
    phone_number: str


class OTPVerifyRequest(BaseModel):
    phone_number: str
    otp: str


class UserCreate(BaseModel):
    phone_number: str
    name: str
    state: str
    district: str
    annual_income: Optional[float] = None
    caste_category: Optional[str] = None  # SC, ST, OBC, General
    gender: Optional[str] = None
    dob: Optional[str] = None


class UserUpdate(BaseModel):
    name: Optional[str] = None
    aadhar_number: Optional[str] = None
    email: Optional[str] = None
    annual_income: Optional[float] = None
    caste_category: Optional[str] = None
    gender: Optional[str] = None
    dob: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    phone_number: str
    name: Optional[str]
    aadhar_number: Optional[str]
    email: Optional[str]
    state: str
    district: str
    annual_income: Optional[float]
    caste_category: Optional[str]
    gender: Optional[str]
    dob: Optional[str]
    is_verified: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class SchemeResponse(BaseModel):
    id: int
    name: str
    code: str
    description: str
    ministry: str
    min_income: Optional[float]
    max_income: Optional[float]
    required_documents: List[str]
    benefits: str
    benefit_amount: Optional[str] = None
    category: str = "general"
    link: Optional[str] = None
    
    class Config:
        from_attributes = True


class EligibilityCheckRequest(BaseModel):
    scheme_code: str
    user_id: Optional[int] = None
    # Or provide details
    annual_income: Optional[float] = None
    state: Optional[str] = None
    caste_category: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[int] = None


class EligibilityCheckResponse(BaseModel):
    is_eligible: bool
    eligibility_score: float  # 0-100 percentage
    matching_reasons: List[str]
    failed_criteria: List[str]


class SchemeApplicationRequest(BaseModel):
    scheme_id: int
    form_data: dict  # Custom form fields


class SchemeApplicationResponse(BaseModel):
    id: int
    user_id: int
    scheme_id: int
    status: str
    eligibility_score: float
    submitted_at: datetime
    digilocker_data: Optional[dict]
    
    class Config:
        from_attributes = True


class DigiLockerIntegrationRequest(BaseModel):
    aadhar_number: str


class DigiLockerResponse(BaseModel):
    aadhar_data: dict
    land_records: Optional[dict]
    
    class Config:
        from_attributes = True


class SchemeMatchResponse(BaseModel):
    scheme_id: int
    name: str
    code: str
    eligibility_score: float
    is_eligible: bool = False
    reasons: List[str]
    failed_criteria: List[str] = []
    ministry: Optional[str] = None
    benefits: Optional[str] = None
