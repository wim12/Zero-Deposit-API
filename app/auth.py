from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.schemas import Token, UserCreate, UserOut
from app.config import settings

from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(password: str) -> str:
        return pwd_context.hash(password) #hashes plaintext password into a hashed version for saving into DB


def verify_password(plain_password: str, hashed_password: str) -> bool: # Boolean verification of password that returns True on verification
        return pwd_context.verify(plain_password, hashed_password)

def create_access_token(subject: str, expiring_minutes: int = None) -> str:
        #Normally, I'd just use the expiration time set in settings (env file), but I'd like to test the jwt token with shorter timeframes, so that's why it's a variable
        minutes_until_expiration = expiring_minutes or settings.access_token_expiring_minutes
        expire_time = datetime.now(timezone.utc) + timedelta(minutes=minutes_until_expiration)
        return jwt.encode({"sub": subject, "exp": expire_time}, settings.secret_key, algorithm="HS256")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        email = payload.get("sub")
        if email is None:
            raise credentials_error
    except JWTError:
        raise credentials_error

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_error
    return user

