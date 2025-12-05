from sqlalchemy.orm import Session
from db import models
from db.security import get_password_hash
import db.schemas as schemas


# ============================
# User CRUD (Register, Login, Admin create)
# ============================

def get_user_by_email(db: Session, email: str):
    """Return a user object by email."""
    return db.query(models.User).filter(models.User.email == email).first()


def get_users(db: Session, skip: int = 0, limit: int = 100):
    """Return a paginated list of users."""
    return db.query(models.User).offset(skip).limit(limit).all()


def create_user(
    db: Session,
    user: schemas.UserCreate,
    role: models.UserRole = models.UserRole.PATIENT
):
    """Create any user (Patient, Doctor, Admin)."""

    hashed_password = get_password_hash(user.password)

    db_user = models.User(
        email=user.email,
        name=user.name,
        phone=user.phone,
        password=hashed_password,
        role=role
    )

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    # If user is a patient → create Patient profile
    if role == models.UserRole.PATIENT:
        db_patient = models.Patient(user_id=db_user.user_id)
        db.add(db_patient)
        db.commit()
        db.refresh(db_patient)

    return db_user


# ============================
# Admin CRUD (Reports & Appointment Listing)
# ============================

def get_all_appointments(db: Session, skip: int = 0, limit: int = 100):
    """Admin: Get all appointments."""
    return db.query(models.Appointment).offset(skip).limit(limit).all()


def create_report(db: Session, report_type: str, generated_by_id: int):
    """
    Create a report record.
    (Real implementation would generate an actual file).
    """
    file_path = f"/reports/{report_type.lower()}_{generated_by_id}.csv"

    db_report = models.Report(
        generated_by=generated_by_id,
        report_type=report_type,
        file_path=file_path
    )

    db.add(db_report)
    db.commit()
    db.refresh(db_report)

    return db_report
