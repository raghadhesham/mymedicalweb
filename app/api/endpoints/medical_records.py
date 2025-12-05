from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import List
import app.schemas as schemas
from db import models
from db.security import (
    get_current_user,
    get_current_doctor_user,
    get_current_admin_user,
)
from app.dependencies import get_db
from db.models import User
from app.services.medical_record_service import MedicalRecordService

router = APIRouter(prefix="/medical-records", tags=["Medical Records"])


@router.post("/", response_model=schemas.MedicalRecordBase)
def create_medical_record(
    record_data: schemas.MedicalRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_doctor_user),
):
    service = MedicalRecordService(db)

    # Get doctor_id from the current user's doctor profile
    doctor = (
        db.query(models.Doctor)
        .filter(models.Doctor.user_id == current_user.user_id)
        .first()
    )

    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor profile not found")

    return service.create_record(record_data, doctor.doctor_id)


@router.get("/patient/{patient_id}", response_model=schemas.MedicalRecordBase)
def get_record_by_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = MedicalRecordService(db)
    return service.get_record_by_patient(patient_id, current_user)


@router.get("/{record_id}", response_model=schemas.MedicalRecordBase)
def get_medical_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = MedicalRecordService(db)
    return service.get_record_by_id(record_id, current_user)


@router.put("/{record_id}", response_model=schemas.MedicalRecordBase)
def update_medical_record(
    record_id: int,
    record_data: schemas.MedicalRecordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_doctor_user),
):
    service = MedicalRecordService(db)
    return service.update_record(record_id, record_data, current_user)


@router.delete("/{record_id}")
def delete_medical_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    service = MedicalRecordService(db)
    return service.delete_record(record_id)


@router.post("/{record_id}/attachments")
def upload_record_attachment(
    record_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = MedicalRecordService(db)
    return service.upload_attachment(record_id, file, current_user)
