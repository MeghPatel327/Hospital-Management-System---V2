from datetime import date
from backend.celery_worker import celery
from backend.models import Doctor, Appointment
from backend.tasks.email_utils import send_email
from sqlalchemy import extract

@celery.task(name="backend.tasks.report_tasks.generate_monthly_report")
def generate_monthly_report():
    """Monthly report task."""
    today = date.today()
    current_year = today.year
    current_month = today.month
    
    # Fetch all doctors
    doctors = Doctor.query.all()
    if not doctors:
        print("No doctors found.")
        return 0
        
    count = 0
    for doctor in doctors:
        # Fetch all appointments for current month for this doctor
        appts = Appointment.query.filter(
            Appointment.doctor_id == doctor.id,
            extract('year', Appointment.date) == current_year,
            extract('month', Appointment.date) == current_month
        ).all()
        
        doctor_name = doctor.user.username if doctor.user else f"Doctor ID {doctor.id}"
        email = f"{doctor.user.username}@example.com"  # Using pseudo email for doctor
        
        subject = f"Monthly Activity Report - {current_year}-{current_month:02d}"
        
        html_body = f"""
        <html>
          <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <h2 style="color: #2c3e50;">Monthly Activity Report for Dr. {doctor_name}</h2>
            <p>Here is your activity summary for {current_year}-{current_month:02d}.</p>
            
            <table border="1" cellpadding="8" cellspacing="0" style="width: 100%; border-collapse: collapse;">
              <tr style="background-color: #f8f9fa;">
                <th style="border: 1px solid #dee2e6;">Date & Time</th>
                <th style="border: 1px solid #dee2e6;">Patient</th>
                <th style="border: 1px solid #dee2e6;">Status</th>
                <th style="border: 1px solid #dee2e6;">Diagnosis</th>
                <th style="border: 1px solid #dee2e6;">Treatment</th>
              </tr>
        """
        
        for a in appts:
            diag = a.treatment.diagnosis if a.treatment and a.treatment.diagnosis else "-"
            rx = a.treatment.prescription if a.treatment and a.treatment.prescription else "-"
            html_body += f"""
              <tr>
                <td style="border: 1px solid #dee2e6;">{a.date.isoformat()} {a.time.strftime("%H:%M")}</td>
                <td style="border: 1px solid #dee2e6;">{a.patient.name}</td>
                <td style="border: 1px solid #dee2e6;">{a.status}</td>
                <td style="border: 1px solid #dee2e6;">{diag}</td>
                <td style="border: 1px solid #dee2e6;">{rx}</td>
              </tr>
            """
            
        html_body += """
            </table>
            <br>
            <p>Thank you,<br><strong>Hospital Management System</strong></p>
          </body>
        </html>
        """
        
        sent = send_email(email, subject, html_body, html=True)
        if sent:
             print(f"Monthly report generated and sent to Dr. {doctor_name}")
        else:
             print(f"Monthly report generated for Dr. {doctor_name} (email sending failed or disabled)")
        count += 1
        
    return count
