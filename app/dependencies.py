from fastapi import Depends
from app.repository.interface import AppointmentRepository
from app.services.appointment import AppointmentService
from app.repository.sql_repository import SQLAppointmentRepository
from app.schemas import (
    AppointmentDB,
    DoctorSchedule,
    AppointmentCreate,
    AppointmentStatus,
)
from datetime import datetime, date, timedelta, time
from typing import List, Optional
from sqlalchemy.orm import Session
from db.dependencies import get_db

# --- CONFIGURATION ---
# Change this to "SQL" to use the real database implementation once it's ready.
REPOSITORY_IMPLEMENTATION = "MOCK"  # Options: "MOCK", "SQL"


# --- MOCK REPOSITORY IMPLEMENTATION (For Testing/Development) ---
# Replace this with your colleague's SQLAlchemy implementation later!
class MockAppointmentRepository(AppointmentRepository):
    """
    A temporary implementation for development/testing.
    It simulates database responses.
    """

    # Internal list to simulate stored appointments
    _appointments: List[AppointmentDB] = [
        AppointmentDB(
            appointment_id=101,
            doctor_id=1,
            patient_id=501,
            start_time=datetime(2025, 12, 1, 10, 0, 0),
            end_time=datetime(2025, 12, 1, 10, 30, 0),
            status=AppointmentStatus.BOOKED,
        )
        # Add more mock data as needed for testing overlap
    ]

    # Internal doctor schedule data
    _doctor_schedule = {
        1: DoctorSchedule(
            doctor_id=1,
            working_hours_start=time(9, 0),
            working_hours_end=time(17, 0),
            appointment_duration_minutes=30,
        )
    }

    async def get_doctor_schedule(self, doctor_id: int) -> Optional[DoctorSchedule]:
        return self._doctor_schedule.get(doctor_id)

    async def get_appointments_by_doctor_on_date(
        self, doctor_id: int, target_date: date
    ) -> List[AppointmentDB]:
        # Filter mock appointments by doctor_id and date
        return [
            appt
            for appt in self._appointments
            if appt.doctor_id == doctor_id and appt.start_time.date() == target_date
        ]

    async def create_new_appointment(
        self, data: AppointmentCreate, calculated_end_time: datetime
    ) -> AppointmentDB:
        # Simulate creating and returning a new appointment
        new_id = len(self._appointments) + 1000
        new_appt = AppointmentDB(
            appointment_id=new_id,
            doctor_id=data.doctor_id,
            patient_id=data.patient_id,
            start_time=data.requested_start_time,
            end_time=calculated_end_time,
            status=AppointmentStatus.BOOKED,
        )
        self._appointments.append(new_appt)
        return new_appt

    async def update_appointment_status(
        self, appointment_id: int, new_status: AppointmentStatus
    ) -> bool:
        # Simulate cancellation logic
        for appt in self._appointments:
            if appt.appointment_id == appointment_id:
                appt.status = new_status
                return True
        return False

    async def get_appointment_by_id(
        self, appointment_id: int
    ) -> Optional[AppointmentDB]:
        for appt in self._appointments:
            if appt.appointment_id == appointment_id:
                return appt
        return None

    async def update_appointment_time(
        self, appointment_id: int, start_time: datetime, end_time: datetime
    ) -> AppointmentDB:
        # Simulate modification
        for appt in self._appointments:
            if appt.appointment_id == appointment_id:
                appt.start_time = start_time
                appt.end_time = end_time
                return appt
        raise ValueError("Appointment not found")


# --- Dependency Provider Functions ---
# The FastAPI developer will use these functions without needing to know the implementation details.


def get_appointment_repository(
    db: Session = Depends(get_db),
) -> AppointmentRepository:
    """Provides the repository instance. Easily swappable."""
    if REPOSITORY_IMPLEMENTATION == "SQL":
        # This is the correct way to inject the session.
        # The 'db' session is managed by FastAPI's dependency injection.
        return SQLAppointmentRepository(db_session=db)
    return MockAppointmentRepository()  # Default to Mock for development


def get_appointment_service(
    repository: AppointmentRepository = Depends(get_appointment_repository),
) -> AppointmentService:
    """Provides the Service Layer instance, injecting the repository dependency."""
    return AppointmentService(repository=repository)
