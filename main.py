from fastapi import FastAPI
from app.api.endpoints import appointments, reports, medical_records, auth, admin


app = FastAPI(
    title="Medical Appointment Core Logic API",
    description="API for appointment booking, conflict checking, and availability.",
)

# API Routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin"])
app.include_router(
    appointments.router, prefix="/api/v1/appointments", tags=["Appointments"]
)
app.include_router(
    medical_records.router,
    prefix="/api/v1",
    tags=["Medical Records"],
)
app.include_router(reports.router, prefix="/api/v1", tags=["Reports"])


@app.get("/", tags=["Root"])
async def read_root():
    """
    Root endpoint to check if the API is running.
    """
    return {"message": "Welcome to the Medical Appointment Core Logic API"}


# You can run this file using: uvicorn main:app --reload
