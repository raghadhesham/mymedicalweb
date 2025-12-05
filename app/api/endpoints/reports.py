from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, date
from typing import List, Dict, Any
from db.security import get_current_admin_user
from db.security import get_current_user
from db.models import User
from app.dependencies import get_db
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/appointments-per-doctor", response_model=List[Dict[str, Any]])
def get_appointments_per_doctor(
    start_date: datetime = Query(
        default_factory=lambda: datetime.now() - timedelta(days=30)
    ),
    end_date: datetime = Query(default_factory=datetime.now),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    service = ReportService(db)
    return service.get_appointments_per_doctor(start_date, end_date)


@router.get(
    "/appointments-per-day", response_model=List[Dict[str, Any]]
)
def get_appointments_per_day(
    target_date: date = Query(default_factory=datetime.now().date),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    service = ReportService(db)
    return service.get_appointments_per_day(target_date)


@router.get(
    "/patient-visit-history/{patient_id}",
    response_model=List[Dict[str, Any]],
)
def get_patient_visit_history(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ReportService(db)
    return service.get_patient_visit_history(patient_id)


@router.get("/system-stats", response_model=Dict[str, int])
def get_system_stats(
    db: Session = Depends(get_db), _: User = Depends(get_current_admin_user)
):
    service = ReportService(db)
    return service.get_system_stats()


# the additional reports


@router.get(
    "/doctor-appointment-stats/{doctor_id}",
    response_model=Dict[str, int],
)
def get_doctor_appointment_stats(
    doctor_id: int,
    start_date: date = Query(None, description="Start date for filtering"),
    end_date: date = Query(None, description="End date for filtering"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    """Get appointment statistics for a specific doctor"""
    service = ReportService(db)
    return service.get_doctor_appointment_stats(doctor_id, start_date, end_date)


@router.get("/patient-demographics", response_model=Dict[str, Any])
def get_patient_demographics(
    db: Session = Depends(get_db), _: User = Depends(get_current_admin_user)
):
    """Get patient demographics statistics"""
    service = ReportService(db)
    return service.get_patient_demographics()


@router.get(
    "/appointment-status-overview",
    response_model=Dict[str, int],
)
def get_appointment_status_overview(
    db: Session = Depends(get_db), _: User = Depends(get_current_admin_user)
):
    """Get overview of appointment statuses"""
    service = ReportService(db)
    return service.get_appointment_status_overview()


# Add a comprehensive report endpoint that combines multiple stats
@router.get("/comprehensive-report", response_model=Dict[str, Any])
def get_comprehensive_report(
    start_date: date = Query(
        default_factory=lambda: datetime.now().date() - timedelta(days=30)
    ),
    end_date: date = Query(default_factory=datetime.now().date),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    """Get a comprehensive report with multiple statistics"""
    service = ReportService(db)

    # Convert date objects to datetime for the service function if needed
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())

    return {
        "system_stats": service.get_system_stats(),
        "appointments_per_doctor": service.get_appointments_per_doctor(
            start_datetime, end_datetime
        ),
        "appointment_status_overview": service.get_appointment_status_overview(),
        "patient_demographics": service.get_patient_demographics(),
        "report_period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        },
    }
