from datetime import date
from backend.celery_worker import celery
from backend.models import Appointment
from backend.tasks.email_utils import send_email

@celery.task(name="backend.tasks.reminder_tasks.send_daily_reminders")
def send_daily_reminders():
    """Daily reminder task."""
    today = date.today()
    
    # Query Appointment table for today's appointments
    appointments = Appointment.query.filter_by(date=today, status="Booked").all()
    
    if not appointments:
        print("No reminders to send today.")
        return 0

    count = 0
    for appt in appointments:
        # Get patient (via relationship)
        patient = appt.patient
        
        # User username is used as pseudo-email alias if no email exists
        email = patient.email if patient.email else f"{patient.user.username}@example.com"
        time_str = appt.time.strftime("%H:%M")
        
        subject = f"Reminder: Your Appointment Today at {time_str}"
        body = f"Hello {patient.name},\n\nThis is a reminder for your appointment with Dr. {appt.doctor.user.username} from the {appt.doctor.department.name} department today at {time_str}.\n\nPlease arrive 15 minutes early.\n\nThank you,\nHospital Management System"

        sent = send_email(email, subject, body)
        if sent:
            print(f"Reminder sent to {email} for appointment at {time_str}")
        else:
            print(f"Printed reminder for {email} for appointment at {time_str} (email sending failed or disabled)")
        count += 1
        
    return count
