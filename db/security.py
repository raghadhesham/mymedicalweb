from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from db import crud, models, schemas
from db.config import settings
from sqlalchemy.orm import Session
from db.dependencies import get_db
import hashlib


# ============================
# Password Hashing
# ============================

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def _prehash(password: str) -> str:
    """Pre-hash passwords to avoid bcrypt 72-byte limit."""
    if isinstance(password, bytes):
        password = password.decode("utf-8", errors="ignore")
    elif not isinstance(password, str):
        password = str(password)

    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password after SHA-256 prehash."""
    pre = _prehash(plain_password)
    return pwd_context.verify(pre, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash password after SHA-256 prehash."""
    pre = _prehash(password)
    return pwd_context.hash(pre)


# ============================
# JWT Utilities
# ============================

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Generate a JWT access token."""
    to_encode = data.copy()

    expire = datetime.utcnow() + (
        expires_delta if expires_delta else timedelta(minutes=15)
    )
    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )


# ============================
# Authentication Dependencies
# ============================

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """Validate JWT token and return the authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        email = payload.get("sub")
        if email is None:
            raise credentials_exception

        token_data = schemas.TokenData(email=email)

    except JWTError:
        raise credentials_exception

    user = crud.get_user_by_email(db, token_data.email)
    if not user:
        raise credentials_exception

    return user


def get_current_admin_user(
    current_user: models.User = Depends(get_current_user),
):
    """Ensure user is an Admin."""
    if current_user.role != models.UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )
    return current_user


def get_current_doctor_user(
    current_user: models.User = Depends(get_current_user),
):
    """Ensure user is a Doctor."""
    if current_user.role != models.UserRole.DOCTOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Doctor privileges required.",
        )
    return current_user
