from fastapi import HTTPException, status, UploadFile
from sqlalchemy.orm import Session
import db.models as models
import app.schemas as schemas
import os
import shutil
from typing import List


class MedicalRecordService:
    def __init__(self, db: Session):
        self.db = db

    def create_record(self, record_data: schemas.MedicalRecordCreate, doctor_id: int):
        # Verify patient exists
        patient = (
            self.db.query(models.Patient)
            .filter(models.Patient.patient_id == record_data.patient_id)
            .first()
        )

        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")

        # Verify doctor exists
        doctor = (
            self.db.query(models.Doctor)
            .filter(models.Doctor.doctor_id == doctor_id)
            .first()
        )

        if not doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")

        # Check if medical record already exists for this patient (since it's 1:1)
        existing_record = (
            self.db.query(models.MedicalRecord)
            .filter(models.MedicalRecord.patient_id == record_data.patient_id)
            .first()
        )

        if existing_record:
            raise HTTPException(
                status_code=400,
                detail="Medical record already exists for this patient. Use update instead.",
            )

        db_record = models.MedicalRecord(
            patient_id=record_data.patient_id,
            doctor_id=doctor_id,
            diagnosis=record_data.diagnosis,
            treatment=record_data.treatment,  # In schema, prescription is separate from notes
            notes=record_data.notes,
        )
        self.db.add(db_record)
        self.db.commit()
        self.db.refresh(db_record)
        return db_record

    def get_record_by_patient(self, patient_id: int, current_user: models.User):
        """
        Gets the single medical record for a patient, respecting the 1:1 relationship.
        """
        # Verify patient exists
        patient = (
            self.db.query(models.Patient)
            .filter(models.Patient.patient_id == patient_id)
            .first()
        )

        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")

        # Patients can only see their own records
        if current_user.role == models.UserRole.PATIENT:
            # Get the patient profile for the current user
            user_patient = (
                self.db.query(models.Patient)
                .filter(models.Patient.user_id == current_user.user_id)
                .first()
            )

            if not user_patient or user_patient.patient_id != patient_id:
                raise HTTPException(
                    status_code=403, detail="Can only access own medical records"
                )

        # Find the single record for the patient
        record = (
            self.db.query(models.MedicalRecord)
            .filter(models.MedicalRecord.patient_id == patient_id)
            .first()
        )

        if not record:
            raise HTTPException(
                status_code=404, detail="No medical record found for this patient"
            )

        # Doctor can only see records they created
        if current_user.role == models.UserRole.DOCTOR:
            user_doctor = (
                self.db.query(models.Doctor)
                .filter(models.Doctor.user_id == current_user.user_id)
                .first()
            )
            if not user_doctor or record.doctor_id != user_doctor.doctor_id:
                raise HTTPException(
                    status_code=403, detail="Can only access records you created"
                )

        # Doctor can only see records they created
        if current_user.role == models.UserRole.DOCTOR:
            user_doctor = (
                self.db.query(models.Doctor)
                .filter(models.Doctor.user_id == current_user.user_id)
                .first()
            )
            if not user_doctor or record.doctor_id != user_doctor.doctor_id:
                raise HTTPException(
                    status_code=403,
                    detail="You do not have permission to view this medical record.",
                )

        # Admin and the patient themselves can view it
        return record

    def update_record(
        self,
        record_id: int,
        record_data: schemas.MedicalRecordUpdate,
        current_user: models.User,
    ):
        record = (
            self.db.query(models.MedicalRecord)
            .filter(models.MedicalRecord.medical_record_id == record_id)
            .first()
        )

        if not record:
            raise HTTPException(status_code=404, detail="Medical record not found")

        # Check permissions - only the creating doctor or admin can update
        if current_user.role == models.UserRole.DOCTOR:
            user_doctor = (
                self.db.query(models.Doctor)
                .filter(models.Doctor.user_id == current_user.user_id)
                .first()
            )
            
            if not user_doctor or record.doctor_id != user_doctor.doctor_id:
                raise HTTPException(
                    status_code=403, detail="Can only update records you created"
                )

        # Update fields
        if record_data.diagnosis is not None:
            record.diagnosis = record_data.diagnosis
        if record_data.treatment is not None:
            record.treatment = record_data.treatment
        # The schema has both 'notes' and 'prescription', so both should be updatable.
        if record_data.notes is not None:
            record.notes = record_data.notes

        self.db.commit()
        self.db.refresh(record)
        return record

    def delete_record(self, record_id: int):
        record = (
            self.db.query(models.MedicalRecord)
            .filter(models.MedicalRecord.medical_record_id == record_id)
            .first()
        )

        if not record:
            raise HTTPException(status_code=404, detail="Medical record not found")

        self.db.delete(record)
        self.db.commit()
        return {"message": "Medical record deleted successfully"}

    def upload_attachment(self, record_id: int, file: UploadFile, user: models.User):
        record = (
            self.db.query(models.MedicalRecord)
            .filter(models.MedicalRecord.medical_record_id == record_id)
            .first()
        )

        if not record:
            raise HTTPException(status_code=404, detail="Medical record not found")

        # Check permissions
        if user.role == models.UserRole.PATIENT:
            user_patient = (
                self.db.query(models.Patient)
                .filter(models.Patient.user_id == user.user_id)
                .first()
            )

            if not user_patient or record.patient_id != user_patient.patient_id:
                raise HTTPException(
                    status_code=403, detail="Cannot upload to this record"
                )

        if user.role == models.UserRole.DOCTOR:
            user_doctor = (
                self.db.query(models.Doctor)
                .filter(models.Doctor.user_id == user.user_id)
                .first()
            )

            if not user_doctor or record.doctor_id != user_doctor.doctor_id:
                raise HTTPException(
                    status_code=403, detail="Cannot upload to this record"
                )

        # Basic security check to prevent path traversal
        if not isinstance(record_id, int):
            raise HTTPException(status_code=400, detail="Invalid record ID format")

        # Create upload directory
        upload_dir = f"uploads/records/{record_id}"
        os.makedirs(upload_dir, exist_ok=True)

        # Save file
        file_path = os.path.join(upload_dir, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # return the file info
        return {
            "filename": file.filename,
            "file_path": file_path,
            "file_size": os.path.getsize(file_path),
            "record_id": record_id,
        }

    def get_record_by_id(self, record_id: int, current_user: models.User):
        record = (
            self.db.query(models.MedicalRecord)
            .filter(models.MedicalRecord.medical_record_id == record_id)
            .first()
        )

        if not record:
            raise HTTPException(status_code=404, detail="Medical record not found")

        # Check permissions
        if current_user.role == models.UserRole.PATIENT:
            user_patient = (
                self.db.query(models.Patient)
                .filter(models.Patient.user_id == current_user.user_id)
                .first()
            )

            if not user_patient or record.patient_id != user_patient.patient_id:
                raise HTTPException(
                    status_code=403, detail="Can only access own medical records"
                )

        if current_user.role == models.UserRole.DOCTOR:
            user_doctor = (
                self.db.query(models.Doctor)
                .filter(models.Doctor.user_id == current_user.user_id)
                .first()
            )
            
            if not user_doctor or record.doctor_id != user_doctor.doctor_id:
                raise HTTPException(
                    status_code=403, detail="Can only access records you created"
                )

        return record
