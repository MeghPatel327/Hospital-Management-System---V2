import os
import csv
from backend.celery_worker import celery
from backend.models import Patient, Appointment
from backend.tasks.email_utils import send_email

@celery.task(name="backend.tasks.export_tasks.export_patient_csv")
def export_patient_csv(patient_id):
    """CSV Export task (Async)."""
    # Fetch patient
    patient = Patient.query.get(patient_id)
    if not patient:
        return "Patient not found."
        
    # Create CSV file filename: patient_<id>.csv
    filename = f"patient_{patient.id}.csv"
    filepath = os.path.abspath(os.path.join(os.getcwd(), filename))
    
    # Fetch all appointments for patient
    appointments = Appointment.query.filter_by(patient_id=patient.id).all()
    
    # Write rows to CSV (user_id, username, consulting doctor, appointment date, diagnosis given, treatment given, next visit)
    with open(filepath, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "username", "consulting_doctor", "appointment_date", "diagnosis", "treatment", "next_visit"])
        
        for appt in appointments:
            p_user_id = patient.user.id
            p_username = patient.user.username
            doc_name = appt.doctor.user.username if appt.doctor.user else "Unknown"
            appt_date = appt.date.isoformat()
            
            diagnosis = ""
            treatment_info = ""
            next_visit = ""
            if appt.treatment:
                if appt.treatment.diagnosis:
                    diagnosis = appt.treatment.diagnosis
                if appt.treatment.prescription:
                    treatment_info = appt.treatment.prescription
                if appt.treatment.next_visit:
                    next_visit = appt.treatment.next_visit.isoformat()
                
            writer.writerow([p_user_id, p_username, doc_name, appt_date, diagnosis, treatment_info, next_visit])
            
    # Send email
    email = patient.email if patient.email else f"{patient.user.username}@example.com"
    subject = "Your Exported Treatment History"
    body = f"Hello {patient.name},\n\nYour requested treatment history export is complete and attached.\n\nThank you,\nHospital Management System"
    
    sent = send_email(email, subject, body, html=False, attachment_path=filepath)
    if sent:
        print(f"Export sent to {email}")
    else:
        print(f"Export successful. Email to {email} skipped or failed.")
            
    # Return filename
    return filename
