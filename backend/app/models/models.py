from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    phone_number = Column(String, unique=True, index=True)
    name = Column(String, nullable=True)
    aadhar_number = Column(String, unique=True, nullable=True, index=True)
    email = Column(String, nullable=True)
    state = Column(String)  # For geographical eligibility
    district = Column(String)
    annual_income = Column(Float, nullable=True)
    caste_category = Column(String, nullable=True)  # SC, ST, OBC, General
    gender = Column(String, nullable=True)
    dob = Column(String, nullable=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    otp_records = relationship("OTPRecord", back_populates="user")
    applications = relationship("SchemeApplication", back_populates="user")


class OTPRecord(Base):
    __tablename__ = "otp_records"
    
    id = Column(Integer, primary_key=True, index=True)
    phone_number = Column(String, index=True)
    otp = Column(String)
    is_verified = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationship
    user = relationship("User", back_populates="otp_records")


class Scheme(Base):
    __tablename__ = "schemes"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    code = Column(String, unique=True, index=True)
    description = Column(Text)
    ministry = Column(String)
    launch_date = Column(String)
    eligible_states = Column(JSON)  # List of state codes
    min_income = Column(Float, nullable=True)
    max_income = Column(Float, nullable=True)
    eligible_castes = Column(JSON)  # List of caste categories
    eligible_genders = Column(JSON)  # List of genders
    min_age = Column(Integer, nullable=True)
    max_age = Column(Integer, nullable=True)
    required_documents = Column(JSON)  # List of documents required
    benefits = Column(Text)
    application_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    applications = relationship("SchemeApplication", back_populates="scheme")


class SchemeApplication(Base):
    __tablename__ = "scheme_applications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    scheme_id = Column(Integer, ForeignKey("schemes.id"))
    status = Column(String, default="submitted")  # submitted, approved, rejected, pending
    eligibility_score = Column(Float)  # Match percentage
    submitted_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    form_data = Column(JSON)  # Store submitted form data
    digilocker_data = Column(JSON, nullable=True)  # Auto-filled Aadhaar + land records
    approval_date = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="applications")
    scheme = relationship("Scheme", back_populates="applications")


class DigiLockerRecord(Base):
    __tablename__ = "digilocker_records"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    aadhar_number = Column(String, unique=True, index=True)
    aadhar_data = Column(JSON)  # Name, DOB, Gender, Address
    land_records = Column(JSON)  # Plot details, ownership
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
