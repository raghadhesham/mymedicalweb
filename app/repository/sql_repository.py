from datetime import datetime, date, time
from typing import List, Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.repository.interface import AppointmentRepository
from app.schemas import (
    AppointmentCreate,
    AppointmentDB,
    DoctorSchedule,
    AppointmentStatus,
)


from db.models import Appointment, Doctor, Patient


class SQLAppointmentRepository(AppointmentRepository):
    """
    SQLAlchemy async implementation of the Appointment Repository.
    """

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    # 1) Get doctor schedule
    async def get_doctor_schedule(self, doctor_id: int) -> Optional[DoctorSchedule]:
        """
        Fetch availability_hours from Doctor table and convert it to a schedule object.
        availability_hours is expected to be something like: "09:00-17:00|30"
        """

        query = select(Doctor).where(Doctor.doctor_id == doctor_id)
        result = await self.db.execute(query)
        doctor = result.scalar_one_or_none()

        if doctor is None:
            return None

        # Example stored format: "09:00-17:00|30"
        raw = doctor.availability_hours

        if raw is None:
            return None

        try:
            time_range, duration_str = raw.split("|")
        except ValueError:
            return None

        start_str, end_str = time_range.split("-")

        working_hours_start = datetime.strptime(start_str.strip(), "%H:%M").time()
        working_hours_end   = datetime.strptime(end_str.strip(), "%H:%M").time()
        duration_minutes    = int(duration_str.strip())

        return DoctorSchedule(
            doctor_id=doctor_id,
            working_hours_start=working_hours_start,
            working_hours_end=working_hours_end,
            appointment_duration_minutes=duration_minutes
        )


    # 2) Get all appointments for a doctor on a specific date
    async def get_appointments_by_doctor_on_date(
        self, doctor_id: int, target_date: date
    ) -> List[AppointmentDB]:

        query = select(Appointment).where(Appointment.doctor_id == doctor_id)
        result = await self.db.execute(query)
        appointments = result.scalars().all()

        filtered = []
        for a in appointments:
            # a.date is a DATE field in your database models
            if a.date == target_date:
                filtered.append(
                    AppointmentDB(
                        appointment_id=a.appointment_id,
                        doctor_id=a.doctor_id,
                        patient_id=a.patient_id,
                        start_time=datetime.combine(a.date, datetime.strptime(a.time, "%H:%M").time()),
                        end_time=None,  # your model does not store end_time
                        status=AppointmentStatus(a.status)
                    )
                )

        return filtered


    # 3) Get appointment by ID
    async def get_appointment_by_id(
        self, appointment_id: int
    ) -> Optional[AppointmentDB]:

        appointment = await self.db.get(Appointment, appointment_id)

        if appointment is None:
            return None

        start_dt = datetime.combine(
            appointment.date,
            datetime.strptime(appointment.time, "%H:%M").time()
        )

        return AppointmentDB(
            appointment_id=appointment.appointment_id,
            doctor_id=appointment.doctor_id,
            patient_id=appointment.patient_id,
            start_time=start_dt,
            end_time=None,
            status=AppointmentStatus(appointment.status)
        )

    # 4) Create new appointment
    async def create_new_appointment(
        self, data: AppointmentCreate, calculated_end_time: datetime
    ) -> AppointmentDB:

        new_appointment = Appointment(
            doctor_id=data.doctor_id,
            patient_id=data.patient_id,
            date=data.requested_start_time.date(),
            time=data.requested_start_time.strftime("%H:%M"),
            status=AppointmentStatus.BOOKED.value
        )

        self.db.add(new_appointment)
        await self.db.commit()
        await self.db.refresh(new_appointment)

        return AppointmentDB(
            appointment_id=new_appointment.appointment_id,
            doctor_id=new_appointment.doctor_id,
            patient_id=new_appointment.patient_id,
            start_time=data.requested_start_time,
            end_time=calculated_end_time,
            status=AppointmentStatus.BOOKED
        )

  
    # 5) Update appointment status
    async def update_appointment_status(
        self, appointment_id: int, new_status: AppointmentStatus
    ) -> bool:

        appointment = await self.db.get(Appointment, appointment_id)

        if appointment is None:
            return False

        appointment.status = new_status.value
        await self.db.commit()
        await self.db.refresh(appointment)
        return True

    # 6) Update appointment time
    async def update_appointment_time(
        self, appointment_id: int, start_time: datetime, end_time: datetime
    ) -> AppointmentDB:

        appointment = await self.db.get(Appointment, appointment_id)

        if appointment is None:
            raise ValueError("Appointment not found")

        appointment.date = start_time.date()
        appointment.time = start_time.strftime("%H:%M")

        await self.db.commit()
        await self.db.refresh(appointment)

        return AppointmentDB(
            appointment_id=appointment.appointment_id,
            doctor_id=appointment.doctor_id,
            patient_id=appointment.patient_id,
            start_time=start_time,
            end_time=end_time,
            status=AppointmentStatus(appointment.status)
        )