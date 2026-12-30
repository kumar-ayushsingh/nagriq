"""
Idempotent seed script to populate the database with sample government schemes.
Safe to run repeatedly and concurrently on startup (skips existing scheme codes).
"""
import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.models.models import Scheme

logger = logging.getLogger(__name__)

SAMPLE_SCHEMES = [
    {
        "name": "PM Kisan Samman Nidhi",
        "code": "PM_KISAN",
        "description": "Direct income support scheme for farmers. Provides ₹6000 per year in three equal installments",
        "ministry": "Ministry of Agriculture & Farmers Welfare",
        "launch_date": "2019-02-01",
        "eligible_states": ["Karnataka", "Tamil Nadu", "Telangana", "Andhra Pradesh", "Maharashtra", "Punjab", "Haryana"],
        "min_income": 0,
        "max_income": 500000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 18,
        "max_age": 75,
        "required_documents": ["Aadhar", "Land Records", "Bank Account", "Mobile Number"],
        "benefits": "₹6000 per year in three installments of ₹2000",
    },
    {
        "name": "Pradhan Mantri Fasal Bima Yojana",
        "code": "PMFBY",
        "description": "Crop insurance scheme to protect farmers from crop losses due to natural calamities",
        "ministry": "Ministry of Agriculture & Farmers Welfare",
        "launch_date": "2016-01-13",
        "eligible_states": ["Karnataka", "Tamil Nadu", "Telangana", "Andhra Pradesh", "Maharashtra", "Punjab"],
        "min_income": 0,
        "max_income": 1000000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 18,
        "max_age": None,
        "required_documents": ["Aadhar", "Land Records", "Crop Proof", "Investment Receipt"],
        "benefits": "Comprehensive crop insurance coverage with premium subsidy",
    },
    {
        "name": "Kisan Credit Card",
        "code": "KCC",
        "description": "Credit facility for farmers at affordable rates for agricultural activities",
        "ministry": "Ministry of Finance",
        "launch_date": "1998-08-01",
        "eligible_states": ["Karnataka", "Tamil Nadu", "Telangana", "Andhra Pradesh", "Maharashtra", "Punjab", "Haryana"],
        "min_income": 0,
        "max_income": 2000000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 21,
        "max_age": 65,
        "required_documents": ["Aadhar", "Land Records", "ID Proof", "Residence Proof"],
        "benefits": "Credit up to ₹3 lakhs with interest subvention, emergency credit facility",
    },
    {
        "name": "Pradhan Mantri Ujjwala Yojana",
        "code": "PMUY",
        "description": "Free LPG connection scheme for BPL households and SC/ST households",
        "ministry": "Ministry of Petroleum & Natural Gas",
        "launch_date": "2016-05-01",
        "eligible_states": ["All"],
        "min_income": 0,
        "max_income": 100000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 18,
        "max_age": None,
        "required_documents": ["Aadhar", "ID Proof", "Residence Proof"],
        "benefits": "Free LPG connection including stove and regulator",
    },
    {
        "name": "Pradhan Mantri Awas Yojana",
        "code": "PMAY",
        "description": "Housing scheme for economically weaker sections, low-income and middle-income groups",
        "ministry": "Ministry of Housing & Urban Poverty Alleviation",
        "launch_date": "2015-06-25",
        "eligible_states": ["All"],
        "min_income": 100000,
        "max_income": 1200000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 21,
        "max_age": 55,
        "required_documents": ["Aadhar", "Income Certificate", "Land Documents", "ID Proof"],
        "benefits": "Subsidy on home loans, up to ₹6.5 lakhs credit",
    },
    {
        "name": "Sukanya Samriddhi Yojana",
        "code": "SSY",
        "description": "Savings scheme for girl child to support higher education and marriage expenses",
        "ministry": "Ministry of Finance",
        "launch_date": "2015-04-01",
        "eligible_states": ["All"],
        "min_income": 0,
        "max_income": None,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Female"],
        "min_age": 0,
        "max_age": 10,
        "required_documents": ["Girl Child Birth Certificate", "ID Proof", "Residence Proof"],
        "benefits": "7.6% annual interest rate, tax benefits, maturity at age 21",
    },
    {
        "name": "National Senior Care Scheme",
        "code": "NSCS",
        "description": "Social security for elderly persons above 60 years of age",
        "ministry": "Ministry of Social Justice",
        "launch_date": "2018-01-01",
        "eligible_states": ["All"],
        "min_income": 0,
        "max_income": 200000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 60,
        "max_age": None,
        "required_documents": ["Aadhar", "Age Proof", "Income Certificate"],
        "benefits": "Monthly social security pension of ₹250-500 depending on state",
    },
    {
        "name": "Pradhan Mantri Shram Yogi Maandhan",
        "code": "PMSYM",
        "description": "Pension scheme for unorganized workers with monthly contribution",
        "ministry": "Ministry of Labour & Employment",
        "launch_date": "2019-02-01",
        "eligible_states": ["All"],
        "min_income": 0,
        "max_income": 300000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 18,
        "max_age": 40,
        "required_documents": ["Aadhar", "ID Proof", "Bank Account Details"],
        "benefits": "₹3000 monthly pension after 60 years with monthly contribution as per age",
    },
]


def seed_schemes(db: Session | None = None) -> int:
    """Insert missing demo schemes idempotently; returns count of newly inserted rows."""
    owns_session = db is None
    if owns_session:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()

    inserted = 0
    try:
        for scheme_data in SAMPLE_SCHEMES:
            existing = db.query(Scheme).filter(Scheme.code == scheme_data["code"]).first()
            if existing:
                continue
            try:
                db.add(Scheme(**scheme_data))
                db.commit()
                inserted += 1
            except IntegrityError:
                db.rollback()
        if inserted:
            logger.info(f"Seeded {inserted} new scheme(s)")
        return inserted
    finally:
        if owns_session:
            db.close()


if __name__ == "__main__":
    count = seed_schemes()
    print(f"[OK] Seeded {count} new scheme(s) ({len(SAMPLE_SCHEMES)} total demo schemes)")
