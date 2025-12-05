from sqlalchemy.orm import Session
from sqlalchemy import func, desc, cast, Date
import db.models as models
from datetime import datetime, timedelta, date
from typing import List, Dict

class ReportService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_appointments_per_doctor(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        # Join Appointment -> User (doctor) by users.user_id, count appointments per doctor name
        results = (
            self.db.query(
                models.User.name.label("doctor_name"),
                func.count(models.Appointment.appointment_id).label("appointment_count"),
            )
            .join(models.User, models.Appointment.doctor_id == models.User.user_id)
            .filter(models.Appointment.start_time.between(start_date, end_date))
            .group_by(models.User.user_id, models.User.name)
            .all()
        )
        return [{"doctor_name": r.doctor_name, "appointment_count": r.appointment_count} for r in results]
    
    def get_appointments_per_day(self, target_date: date = None):
        if not target_date:
            target_date = datetime.now().date()
        results = (
            self.db.query(
                cast(models.Appointment.start_time, Date).label("appointment_day"),
                func.count(models.Appointment.appointment_id).label("appointment_count"),
            )
            .filter(cast(models.Appointment.start_time, Date) == target_date)
            .group_by(cast(models.Appointment.start_time, Date))
            .all()
        )
        return [{"date": r.appointment_day, "appointment_count": r.appointment_count} for r in results]
    
    def get_patient_visit_history(self, patient_id: int):
        # Join doctor user to fetch the doctor's name; specialization from Doctor via doctor_profile
        results = (
            self.db.query(
                models.Appointment.start_time,
                models.User.name.label("doctor_name"),
                models.Doctor.specialization,
                models.Appointment.status,
                models.MedicalRecord.diagnosis,
            )
            .join(models.User, models.Appointment.doctor_id == models.User.user_id)
            .outerjoin(
                models.MedicalRecord,
                models.Appointment.appointment_id == models.MedicalRecord.appointment_id,
            )
            .outerjoin(
                models.Doctor,
                models.Doctor.user_id == models.Appointment.doctor_id,
            )
            .filter(models.Appointment.patient_id == patient_id)
            .order_by(desc(models.Appointment.start_time))
            .all()
        )
        return [
            {
                "appointment_date": r.start_time.date() if r.start_time else None,
                "appointment_time": r.start_time.time() if r.start_time else None,
                "doctor_name": r.doctor_name,
                "specialization": r.specialization,
                "status": r.status,
                "diagnosis": r.diagnosis,
            }
            for r in results
        ]
    
    def get_system_stats(self):
        total_patients = self.db.query(models.Patient).count()
        total_doctors = self.db.query(models.Doctor).count()
        total_appointments = self.db.query(models.Appointment).count()
        today = datetime.now().date()
        today_appointments = (
            self.db.query(models.Appointment)
            .filter(cast(models.Appointment.start_time, Date) == today)
            .count()
        )
        total_users = self.db.query(models.User).count()
        return {
            "total_patients": total_patients,
            "total_doctors": total_doctors,
            "total_appointments": total_appointments,
            "today_appointments": today_appointments,
            "total_users": total_users,
        }
    
    def get_doctor_appointment_stats(self, doctor_id: int, start_date: date = None, end_date: date = None):
        query = self.db.query(
            models.Appointment.status,
            func.count(models.Appointment.appointment_id).label("count"),
        ).filter(models.Appointment.doctor_id == doctor_id)
        
        if start_date:
            query = query.filter(cast(models.Appointment.start_time, Date) >= start_date)
        if end_date:
            query = query.filter(cast(models.Appointment.start_time, Date) <= end_date)
        
        results = query.group_by(models.Appointment.status).all()
        return {str(r.status): r.count for r in results}
    
    def get_patient_demographics(self):
        gender_stats = (
            self.db.query(
                models.Patient.gender,
                func.count(models.Patient.patient_id).label("count"),
            )
            .group_by(models.Patient.gender)
            .all()
        )
        # SQLite portability: compute age groups in Python
        patients = (
            self.db.query(models.Patient.date_of_birth)
            .filter(models.Patient.date_of_birth.isnot(None))
            .all()
        )
        age_buckets: Dict[str, int] = {}
        today = datetime.now().date()
        for (dob,) in patients:
            if dob is None:
                continue
            age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            bucket_start = (age // 10) * 10
            key = f"{bucket_start}-{bucket_start+9}"
            age_buckets[key] = age_buckets.get(key, 0) + 1
        return {
            "gender_distribution": { (g or 'Unknown'): c for g, c in gender_stats },
            "age_groups": age_buckets,
        }
    
    def get_appointment_status_overview(self):
        results = (
            self.db.query(
                models.Appointment.status,
                func.count(models.Appointment.appointment_id).label("count"),
            )
            .group_by(models.Appointment.status)
            .all()
        )
        return {str(r.status): r.count for r in results}