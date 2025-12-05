from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from db import crud, models
from db.security import get_db, get_current_admin_user
import db.schemas as schemas

router = APIRouter()


@router.post(
    "/users",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin_user)],
)
def create_any_user(
    user: schemas.AdminUserCreate,
    db: Session = Depends(get_db),
):
    """
    UC11: Admin creates a new user (Patient, Doctor, or another Admin).
    """
    db_user = crud.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_user(db=db, user=user, role=user.role)


@router.get(
    "/users",
    response_model=List[schemas.UserResponse],
    dependencies=[Depends(get_current_admin_user)],
)
def read_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """
    UC11: Admin views all system users.
    """
    users = crud.get_users(db, skip=skip, limit=limit)
    return users


@router.get(
    "/appointments",
    response_model=List[schemas.AppointmentResponse],
    dependencies=[Depends(get_current_admin_user)],
)
def read_all_appointments(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """
    UC12: Admin monitors all appointments.
    """
    appointments = crud.get_all_appointments(db, skip=skip, limit=limit)
    return appointments
