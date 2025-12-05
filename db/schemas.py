from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from db.models import UserRole, AppointmentStatus


# ==================
# Base Schemas
# ==================

class UserBase(BaseModel):
    email: EmailStr
    name: str
    phone: Optional[str] = None


# ==================
# Authentication Schemas
# ==================

class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(UserBase):
    user_id: int
    role: UserRole
    created_at: datetime

    class Config:
        orm_mode = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


# ==================
# Admin Schemas
# ==================

class AdminUserCreate(UserCreate):
    role: UserRole


# ==================
# Response Schemas for Other Modules
# ==================

class ReportResponse(BaseModel):
    report_id: int
    generated_by: int
    report_type: str
    file_path: str
    created_at: datetime

    class Config:
        orm_mode = True


class AppointmentResponse(BaseModel):
    appointment_id: int
    patient_id: int
    doctor_id: int
    start_time: datetime
    status: AppointmentStatus

    class Config:
        orm_mode = True
