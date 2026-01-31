from datetime import datetime, timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from app.auth.security import create_access_token, get_password_hash, verify_password, settings
from app.db.mongodb import get_collection
from app.db.models import UserModel
from pydantic import BaseModel, EmailStr

router = APIRouter(prefix="/auth", tags=["auth"])

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None

class Token(BaseModel):
    access_token: str
    token_type: str

@router.post("/signup", response_model=UserModel)
async def signup(user_in: UserCreate):
    users_collection = get_collection("users")
    existing_user = await users_collection.find_one({"email": user_in.email})
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="User with this email already exists"
        )
    
    user_data = {
        "email": user_in.email,
        "password_hash": get_password_hash(user_in.password),
        "full_name": user_in.full_name,
        "created_at": datetime.utcnow()
    }
    
    result = await users_collection.insert_one(user_data)
    user_data["_id"] = str(result.inserted_id)
    return UserModel(**user_data)

@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    users_collection = get_collection("users")
    user_data = await users_collection.find_one({"email": form_data.username})
    
    if not user_data or not verify_password(form_data.password, user_data["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        subject=user_data["email"], expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}
