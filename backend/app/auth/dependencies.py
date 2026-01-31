from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from app.config import get_settings
from app.db.mongodb import get_collection
from app.db.models import UserModel
from app.auth.security import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserModel:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    users_collection = get_collection("users")
    user_data = await users_collection.find_one({"email": email})
    
    if user_data is None:
        raise credentials_exception
    
    # Convert ObjectId to string for Pydantic
    user_data["_id"] = str(user_data["_id"])
    return UserModel(**user_data)
