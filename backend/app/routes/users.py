from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import User
from app.schemas.schemas import UserCreate, UserUpdate, UserResponse

router = APIRouter(prefix="/api/users", tags=["users"])


@router.post("/register", response_model=UserResponse)
def register_user(request: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if phone number already exists
    existing_user = db.query(User).filter(User.phone_number == request.phone_number).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Phone number already registered"
        )
    
    # Create new user
    user = User(
        phone_number=request.phone_number,
        name=request.name,
        state=request.state,
        district=request.district,
        annual_income=request.annual_income,
        caste_category=request.caste_category,
        gender=request.gender,
        dob=request.dob
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return user


@router.get("/profile/{user_id}", response_model=UserResponse)
def get_user_profile(user_id: int, db: Session = Depends(get_db)):
    """Get user profile"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user


@router.put("/profile/{user_id}", response_model=UserResponse)
def update_user_profile(user_id: int, request: UserUpdate, db: Session = Depends(get_db)):
    """Update user profile"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update fields
    if request.name is not None:
        user.name = request.name
    if request.aadhar_number is not None:
        user.aadhar_number = request.aadhar_number
    if request.email is not None:
        user.email = request.email
    if request.annual_income is not None:
        user.annual_income = request.annual_income
    if request.caste_category is not None:
        user.caste_category = request.caste_category
    if request.gender is not None:
        user.gender = request.gender
    if request.dob is not None:
        user.dob = request.dob
    
    db.commit()
    db.refresh(user)
    
    return user


@router.get("/by-phone/{phone_number}", response_model=UserResponse)
def get_user_by_phone(phone_number: str, db: Session = Depends(get_db)):
    """Get user by phone number"""
    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user
