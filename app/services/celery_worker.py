from celery import Celery
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from datetime import datetime

celery = Celery(
    "medical_app",
    broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    backend=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
)


@celery.task
def send_email_notification(
    recipient_email: str, subject: str, template_name: str, context: dict
):
    """Send email notification using SMTP"""

    # Email configuration
    smtp_server = os.getenv("SMTP_SERVER")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")

    # Create message
    msg = MIMEMultipart()
    msg["From"] = smtp_username
    msg["To"] = recipient_email
    msg["Subject"] = subject

    # Generate email body from template
    body = generate_email_body(template_name, context)
    msg.attach(MIMEText(body, "html"))

    # Send email
    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(smtp_username, smtp_password)
        server.send_message(msg)
        server.quit()

        # Return success result that can be stored in Notification model
        return {
            "status": "sent",
            "recipient_email": recipient_email,
            "sent_at": datetime.now().isoformat(),
        }
    except Exception as e:
        # Return failure result that can be stored in Notification model
        return {
            "status": "failed",
            "recipient_email": recipient_email,
            "error": str(e),
            "sent_at": datetime.now().isoformat(),
        }


def generate_email_body(template_name: str, context: dict) -> str:
    """Generate email body from template"""
    # It's better to load templates from files (e.g., in a 'templates' directory)
    # This separates presentation from logic.
    template_path = os.path.join("app", "templates", f"{template_name}.html")
    try:
        with open(template_path, "r") as f:
            template_str = f.read()
        return template_str.format(**context)
    except FileNotFoundError:
        return f"Error: Template {template_name}.html not found."


@celery.task
def log_notification_to_db(
    user_id: int, appointment_id: int, message: str, notification_type: str
):
    """Task to log notification to database"""
    # Celery tasks should create their own DB session
    from db.session import SessionLocal
    from db.models import Notification

    db_session = SessionLocal()
    try:
        # Create new notification record
        notification = Notification(
            user_id=user_id,
            appointment_id=appointment_id,
            message=message,
            notification_type=notification_type,
            delivery_status="PENDING",  # pending until email task confirms success/failure
        )
        db_session.add(notification)
        db_session.commit()
        return notification.notification_id
    except Exception as e:
        db_session.rollback()
        print(
            f"Failed to log notification to DB: {e}"
        )  # Use a proper logger here in production
    finally:
        db_session.close()
