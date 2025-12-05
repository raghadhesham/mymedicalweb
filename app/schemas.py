from pydantic import BaseModel
from datetime import datetime, time
from typing import Optional
from enum import Enum


# ======================
# Role Enum
# ======================

class Role(str, Enum):
    PATIENT = "patient"
    DOCTOR = "doctor"
    ADMIN = "admin"


# ======================
# Medical Record Schemas
# ======================

class MedicalRecordBase(BaseModel):
    diagnosis: str
    treatment: Optional[str] = None
    notes: Optional[str] = None
    prescription: Optional[str] = None
    record_date: Optional[datetime] = None


class MedicalRecordCreate(MedicalRecordBase):
    patient_id: int


class MedicalRecordUpdate(BaseModel):
    diagnosis: Optional[str] = None
    treatment: Optional[str] = None
    notes: Optional[str] = None
    prescription: Optional[str] = None
    record_date: Optional[datetime] = None


# ======================
# Appointment Enums
# ======================

class AppointmentStatus(str, Enum):
    BOOKED = "Booked"
    CANCELLED = "Cancelled"
    COMPLETED = "Completed"


# ======================
# Database Layer Schemas
# ======================

class DoctorSchedule(BaseModel):
    """Represents the doctor's working hours and appointment slot duration."""
    doctor_id: int
    working_hours_start: time
    working_hours_end: time
    appointment_duration_minutes: int


class AppointmentDB(BaseModel):
    """Full appointment record returned from the DB layer."""
    appointment_id: int
    doctor_id: int
    patient_id: int
    start_time: datetime
    end_time: datetime
    status: AppointmentStatus


# ======================
# API Input Schemas
# ======================

class AppointmentCreate(BaseModel):
    """Data required for creating a new appointment."""
    doctor_id: int
    patient_id: int
    requested_start_time: datetime


class AppointmentModify(BaseModel):
    """Data for modifying an existing appointment."""
    new_start_time: datetime
