# models.py
from datetime import datetime
import enum
from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    DateTime,
    ForeignKey,
    Text,
    Enum,
    func,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class UserRole(str, enum.Enum):
    PATIENT = "PATIENT"
    DOCTOR = "DOCTOR"
    ADMIN = "ADMIN"


# User (Generated_by_user relationship fix applied here)
class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(50))
    password = Column(String(255), nullable=False) 
    role = Column(Enum(UserRole), nullable=False)

    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    patient_profile = relationship(
        "Patient", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    doctor_profile = relationship(
        "Doctor", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    notifications = relationship(
        "Notification", back_populates="user", cascade="all, delete-orphan"
    )
    # FIX for Report.generated_by: points to the relationship name
    reports = relationship(
        "Report", back_populates="generated_by_user", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<User(id={self.user_id} email={self.email})>"


# Patient (Relationship definition unchanged, but now correctly backed by Appointment)
class Patient(Base):
    __tablename__ = "patients"

    patient_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        Integer, ForeignKey("users.user_id"), nullable=False, unique=True
    )
    gender = Column(String(20))
    date_of_birth = Column(Date)
    address = Column(String(255))

    user = relationship("User", back_populates="patient_profile")
    # This relationship now works because Appointment.patient_id points to patients.patient_id
    appointments = relationship(
        "Appointment", back_populates="patient", cascade="all, delete-orphan"
    )
    medical_records = relationship(
    "MedicalRecord",
    back_populates="patient",
    cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Patient(id={self.patient_id} user_id={self.user_id})>"


# Doctor (Relationship definition unchanged, but now correctly backed by Appointment)
class Doctor(Base):
    __tablename__ = "doctors"

    doctor_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        Integer, ForeignKey("users.user_id"), nullable=False, unique=True
    )
    specialization = Column(String(150))
    room_number = Column(String(50))
    availability_hours = Column(String(255))

    user = relationship("User", back_populates="doctor_profile")
    # This relationship now works because Appointment.doctor_id points to doctors.doctor_id
    appointments = relationship(
        "Appointment", back_populates="doctor", cascade="all, delete-orphan"
    )
    medical_records = relationship(
        "MedicalRecord", back_populates="doctor", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Doctor(id={self.doctor_id} specialization={self.specialization})>"


class AppointmentStatus(str, enum.Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"


# Appointment (ALL FIXES applied here)
class Appointment(Base):
    __tablename__ = "appointments"

    appointment_id = Column(Integer, primary_key=True, autoincrement=True)
    
    # FIX 1: Patient foreign key points to the patients table
    patient_id = Column(
        Integer, ForeignKey("patients.patient_id"), nullable=False
    ) 
    # FIX 2: Doctor foreign key points to the doctors table
    doctor_id = Column(Integer, ForeignKey("doctors.doctor_id"), nullable=False) 
    
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    status = Column(
        Enum(AppointmentStatus), nullable=False, default=AppointmentStatus.PENDING
    )
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationship for Patient (links to Patient model)
    patient = relationship("Patient", back_populates="appointments", foreign_keys=[patient_id])
    # Relationship for Doctor (links to Doctor model)
    doctor = relationship("Doctor", back_populates="appointments", foreign_keys=[doctor_id])
    
    notifications = relationship(
        "Notification", back_populates="appointment", cascade="all, delete-orphan"
    )
    medical_records = relationship("MedicalRecord", back_populates="appointment")


    def __repr__(self):
        return f"<Appointment(id={self.appointment_id} status={self.status})>"


# Medical Record (Requires attention due to changes in Appointment and User/Profile split)
class MedicalRecord(Base):
    __tablename__ = "medical_records"

    medical_record_id = Column(Integer, primary_key=True, autoincrement=True)
    # Recommended FIX 3: Link to Patient.patient_id
    patient_id = Column(Integer, ForeignKey("patients.patient_id"), nullable=False)
    # Recommended FIX 4: Link to Doctor.doctor_id
    doctor_id = Column(Integer, ForeignKey("doctors.doctor_id"), nullable=False)
    
    appointment_id = Column(
        Integer, ForeignKey("appointments.appointment_id"), nullable=True
    )

    diagnosis = Column(Text)
    treatment = Column(Text)
    notes = Column(Text)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships linked to profiles
    patient = relationship("Patient", back_populates="medical_records")
    doctor = relationship("Doctor", back_populates="medical_records", foreign_keys=[doctor_id])
    appointment = relationship("Appointment", back_populates="medical_records")

    def __repr__(self):
        return f"<MedicalRecord(id={self.medical_record_id} patient={self.patient_id})>"


# Notification (No changes needed)
class Notification(Base):
    __tablename__ = "notifications"

    notification_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    appointment_id = Column(
        Integer,
        ForeignKey("appointments.appointment_id"),
        nullable=True,
    )
    message = Column(Text, nullable=False)
    notification_type = Column(String(50))
    delivery_status = Column(
        String(50), default="PENDING"
    )
    sent_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = relationship("User", back_populates="notifications")
    appointment = relationship("Appointment", back_populates="notifications")

    def __repr__(self):
        return f"<Notification(id={self.notification_id} user={self.user_id})>"


# Report (First fix applied here)
class Report(Base):
    __tablename__ = "reports"

    report_id = Column(Integer, primary_key=True, autoincrement=True)
    generated_by = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False,
    )
    report_type = Column(String(50))
    file_path = Column(String(255))
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    generated_by_user = relationship("User", back_populates="reports")

    def __repr__(self):
        return f"<Report(id={self.report_id} by={self.generated_by} type={self.report_type})>"