import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from app import config  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.models import Scheme, User  # noqa: E402
from app.security import create_access_token  # noqa: E402

SAMPLE_SCHEMES = [
    {
        "name": "PM Kisan Samman Nidhi",
        "code": "PM_KISAN",
        "description": "Direct income support for farmers",
        "ministry": "Ministry of Agriculture & Farmers Welfare",
        "launch_date": "2019-02-01",
        "eligible_states": ["Karnataka", "Tamil Nadu", "Telangana", "Andhra Pradesh"],
        "min_income": 0,
        "max_income": 500000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 18,
        "max_age": 75,
        "required_documents": ["Aadhar", "Land Records"],
        "benefits": "₹6000 per year",
    },
    {
        "name": "Pradhan Mantri Ujjwala Yojana",
        "code": "PMUY",
        "description": "Free LPG connection scheme",
        "ministry": "Ministry of Petroleum & Natural Gas",
        "launch_date": "2016-05-01",
        "eligible_states": ["All"],
        "min_income": 0,
        "max_income": 100000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 18,
        "max_age": None,
        "required_documents": ["Aadhar"],
        "benefits": "Free LPG connection",
    },
    {
        "name": "Sukanya Samriddhi Yojana",
        "code": "SSY",
        "description": "Savings scheme for girl child",
        "ministry": "Ministry of Finance",
        "launch_date": "2015-04-01",
        "eligible_states": ["All"],
        "min_income": 0,
        "max_income": None,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Female"],
        "min_age": 0,
        "max_age": 10,
        "required_documents": ["Girl Child Birth Certificate"],
        "benefits": "7.6% annual interest rate",
    },
    {
        "name": "National Senior Care Scheme",
        "code": "NSCS",
        "description": "Social security for elderly persons",
        "ministry": "Ministry of Social Justice",
        "launch_date": "2018-01-01",
        "eligible_states": ["All"],
        "min_income": 0,
        "max_income": 200000,
        "eligible_castes": ["General", "OBC", "SC", "ST"],
        "eligible_genders": ["Male", "Female"],
        "min_age": 60,
        "max_age": None,
        "required_documents": ["Aadhar", "Age Proof"],
        "benefits": "Monthly pension",
    },
]


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    for data in SAMPLE_SCHEMES:
        session.add(Scheme(**data))
    session.commit()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def demo_mode(monkeypatch):
    monkeypatch.setattr(config, "DEMO_MODE", True)
    yield


@pytest.fixture()
def ramesh_user(db_session):
    user = User(
        phone_number="9999999999",
        name="Ramesh Kumar",
        state="Telangana",
        district="Warangal",
        annual_income=80000,
        caste_category="OBC",
        gender="Male",
        dob="1981-05-15",
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def other_user(db_session):
    user = User(
        phone_number="8888888888",
        name="Sita Devi",
        state="Karnataka",
        district="Mysuru",
        annual_income=150000,
        caste_category="SC",
        gender="Female",
        dob="1992-03-10",
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def auth_headers(user: User) -> dict:
    token = create_access_token(user_id=user.id, phone=user.phone_number, name=user.name)
    return {"Authorization": f"Bearer {token}"}
