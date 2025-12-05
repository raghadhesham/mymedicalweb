# app/api/endpoints/auth.py
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from db import crud, models
from db.config import settings
from db.security import (
    create_access_token,
    get_db,
    verify_password,
    get_current_active_user,
)
import db.schemas as schemas

router = APIRouter(tags=["Authentication"])


@router.post(
    "/register/patient",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_patient(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """
    Public endpoint: Register a new Patient account.
    This creates the User and (if available) a patient profile record.
    """
    if crud.get_user_by_email(db, email=user.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    created_user = crud.create_user(db=db, user=user, role=models.UserRole.PATIENT)

    # If your crud module provides a convenience function to create the patient profile,
    # call it; otherwise, crud.create_user should already create the linked Patient row.
    if hasattr(crud, "create_patient_profile"):
        try:
            # try to create a patient profile if that helper exists
            crud.create_patient_profile(db=db, user_id=created_user.user_id)
        except Exception:
            # don't fail registration if the helper isn't implemented or fails;
            # the user was created — surface detailed errors in logs if needed.
            pass

    return created_user


@router.post(
    "/register/doctor",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_doctor(
    user: schemas.UserCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
):
    """
    Admin-only endpoint: create a DOCTOR user.
    The request body uses the same UserCreate schema but the caller must be an ADMIN.
    """
    if current_user.role != models.UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can create doctors")

    if crud.get_user_by_email(db, email=user.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    created_user = crud.create_user(db=db, user=user, role=models.UserRole.DOCTOR)

    # Create doctor profile if helper exists
    if hasattr(crud, "create_doctor_profile"):
        try:
            crud.create_doctor_profile(db=db, user_id=created_user.user_id)
        except Exception:
            pass

    return created_user


@router.post(
    "/register/admin",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_admin(
    user: schemas.UserCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
):
    """
    Admin-only endpoint: create another ADMIN.
    This is intentionally restricted; you may remove this route if you prefer only super-admins
    or environment-based admin creation.
    """
    if current_user.role != models.UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can create admins")

    if crud.get_user_by_email(db, email=user.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    created_user = crud.create_user(db=db, user=user, role=models.UserRole.ADMIN)
    return created_user


@router.post("/token", response_model=schemas.Token)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    Exchange email+password for a JWT access token.
    Note: OAuth2PasswordRequestForm uses 'username' field for email in most clients.
    """
    user = crud.get_user_by_email(db, email=form_data.username)
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token_payload = {
        "sub": user.email,
        "role": user.role.value if hasattr(user.role, "value") else str(user.role),
        "user_id": getattr(user, "user_id", None) or getattr(user, "id", None),
    }
    access_token = create_access_token(data=token_payload, expires_delta=access_token_expires)

    # Return token and some useful metadata for frontend (role + user_id)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": token_payload["role"],
        "user_id": token_payload["user_id"],
    }


@router.get("/me", response_model=schemas.UserResponse)
def read_users_me(current_user: models.User = Depends(get_current_active_user)):
    """
    Return the current authenticated user's public info.
    """
    return current_user
