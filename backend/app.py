from functools import wraps
from flask import Flask, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash
import json
from flask_cors import CORS
import redis
from dotenv import load_dotenv

load_dotenv()

from backend.models import Appointment, Department, Doctor, Patient, Treatment, User, db

app = Flask(__name__)
CORS(app, supports_credentials=True, origins=["http://localhost:8080", "http://127.0.0.1:8080"])

# ── Configuration ──────────────────────────────────────────────────────────────
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///hms.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "change-me-in-production"

# ── Initialize extensions ──────────────────────────────────────────────────────
db.init_app(app)

# ── Redis Caching (Optional) ───────────────────────────────────────────────────
try:
    redis_client = redis.Redis(
        host='localhost',
        port=6379,
        db=1,
        decode_responses=True,
        socket_connect_timeout=2
    )
    redis_client.ping()
    print("[INFO] Redis connected successfully.")
except Exception as e:
    print(f"[WARNING] Redis connection failed: {e}. Caching will be disabled.")
    redis_client = None

def get_cache(key):
    if not redis_client: return None
    try:
        val = redis_client.get(key)
        if val:
            return json.loads(val)
    except Exception:
        pass
    return None

def set_cache(key, value, expiry=300):
    if not redis_client: return
    try:
        redis_client.setex(key, expiry, json.dumps(value))
    except Exception:
        pass

def delete_cache(key):
    if not redis_client: return
    try:
        redis_client.delete(key)
    except Exception:
        pass


# ── Helpers ────────────────────────────────────────────────────────────────────
def create_default_admin():
    """Create a default admin user (hashed password) if none exists."""
    if not User.query.filter_by(username="admin").first():
        admin = User(
            username="admin",
            password=generate_password_hash("admin123"),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()
        print("[INFO] Default admin created  (username=admin, password=admin123)")
    else:
        print("[INFO] Admin user already exists, skipping creation.")


def role_required(role):
    """Decorator: Allow access only if the logged-in user has the given role."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return jsonify({"error": "Unauthorized – please log in"}), 401
            if session.get("role") != role:
                return jsonify({"error": "Forbidden – insufficient permissions"}), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ── Bootstrap ──────────────────────────────────────────────────────────────────
with app.app_context():
    db.create_all()
    create_default_admin()


# ── Public routes ──────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return jsonify({"message": "HMS V2 API is running."}), 200


@app.route("/register", methods=["POST"])
def register():
    """Register a new patient account."""
    data = request.get_json(silent=True) or {}

    required = ["username", "password"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    if User.query.filter_by(username=data["username"]).first():
        return jsonify({"error": "Username already taken"}), 409

    user = User(
        username=data["username"],
        password=generate_password_hash(data["password"]),
        role="patient",
    )
    db.session.add(user)
    db.session.flush()          # get user.id before commit

    patient = Patient(
        user_id=user.id,
        name=data.get("name", "New Patient"),
        age=int(data.get("age", 25)),
        gender=data.get("gender", "Other"),
        contact=data.get("contact", "0000000000"),
        email=data.get("email", ""),
    )
    db.session.add(patient)
    db.session.commit()

    delete_cache("admin_dashboard")

    return jsonify({"message": "Registration successful"}), 201


@app.route("/login", methods=["POST"])
def login():
    """Validate credentials and create a session."""
    data = request.get_json(silent=True) or {}

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password, password):
        return jsonify({"error": "Invalid username or password"}), 401

    if not user.is_active:
        return jsonify({"error": "Account deactivated"}), 403

    session.clear()
    session["user_id"] = user.id
    session["role"] = user.role

    return jsonify({"message": "Login successful", "role": user.role}), 200


@app.route("/logout")
def logout():
    """Clear the current session."""
    session.clear()
    return jsonify({"message": "Logged out successfully"}), 200


# ── Department routes (public-ish) ────────────────────────────────────────────
@app.route("/departments", methods=["GET"])
def list_departments():
    """Return all departments (accessible by any logged-in user)."""
    departments = Department.query.all()
    return jsonify([{"id": d.id, "name": d.name, "description": d.description} for d in departments]), 200


@app.route("/departments", methods=["POST"])
@role_required("admin")
def create_department():
    """Create a new department (admin only)."""
    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    if not name:
        return jsonify({"error": "Department name is required"}), 400
    if Department.query.filter_by(name=name).first():
        return jsonify({"error": "Department already exists"}), 409
    dept = Department(name=name, description=data.get("description", ""))
    db.session.add(dept)
    db.session.commit()
    return jsonify({"message": "Department created", "id": dept.id, "name": dept.name}), 201


# ── Admin routes ──────────────────────────────────────────────────────────────
@app.route("/admin/dashboard")
@role_required("admin")
def admin_dashboard():
    """Return high-level counts for the admin overview."""
    cache_key = "admin_dashboard"
    cached_data = get_cache(cache_key)
    if cached_data:
        return jsonify(cached_data), 200

    result = {
        "total_doctors":      Doctor.query.count(),
        "total_patients":     Patient.query.count(),
        "total_appointments": Appointment.query.count(),
    }
    set_cache(cache_key, result)
    return jsonify(result), 200


@app.route("/admin/add-doctor", methods=["POST"])
@role_required("admin")
def admin_add_doctor():
    """Create a new doctor account."""
    data = request.get_json(silent=True) or {}

    required = ["username", "password", "department_id"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    if User.query.filter_by(username=data["username"]).first():
        return jsonify({"error": "Username already taken"}), 409

    if not Department.query.get(data["department_id"]):
        return jsonify({"error": "Department not found"}), 404

    user = User(
        username=data["username"],
        password=generate_password_hash(data["password"]),
        role="doctor",
    )
    db.session.add(user)
    db.session.flush()          # populate user.id before commit

    doctor = Doctor(
        user_id=user.id,
        department_id=int(data["department_id"]),
        availability=data.get("availability", ""),
    )
    db.session.add(doctor)
    db.session.commit()

    delete_cache("doctors_list")
    delete_cache("admin_dashboard")

    return jsonify({"message": "Doctor added successfully", "doctor_id": doctor.id}), 201


@app.route("/admin/update-doctor/<int:doctor_id>", methods=["PUT"])
@role_required("admin")
def admin_update_doctor(doctor_id):
    """Update department, availability, or active_status of a doctor."""
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404

    data = request.get_json(silent=True) or {}

    if "department_id" in data:
        if not Department.query.get(data["department_id"]):
            return jsonify({"error": "Department not found"}), 404
        doctor.department_id = int(data["department_id"])

    if "availability" in data:
        doctor.availability = data["availability"]

    if "active_status" in data:
        doctor.active_status = bool(data["active_status"])

    db.session.commit()

    delete_cache("doctors_list")
    delete_cache("admin_dashboard")

    return jsonify({
        "message":       "Doctor updated successfully",
        "doctor_id":     doctor.id,
        "department_id": doctor.department_id,
        "availability":  doctor.availability,
        "active_status": doctor.active_status,
    }), 200


@app.route("/admin/search-doctor")
@role_required("admin")
def admin_search_doctor():
    """Search doctors by username or department name."""
    name = request.args.get("name", "").strip()
    if not name:
        return jsonify({"error": "Query parameter 'name' is required"}), 400

    cache_key = f"search_doctor_{name}"
    cached_data = get_cache(cache_key)
    if cached_data:
        return jsonify(cached_data), 200

    like = f"%{name}%"
    doctors = (
        Doctor.query
        .join(Doctor.user)
        .join(Doctor.department)
        .filter(
            db.or_(
                User.username.ilike(like),
                Department.name.ilike(like),
            )
        )
        .all()
    )

    result = [
        {
            "doctor_id":     d.id,
            "username":      d.user.username,
            "department":    d.department.name,
            "availability":  d.availability,
            "active_status": d.active_status,
        }
        for d in doctors
    ]
    set_cache(cache_key, result)
    return jsonify(result), 200


@app.route("/admin/search-patient")
@role_required("admin")
def admin_search_patient():
    """Search patients by username."""
    name = request.args.get("name", "").strip()
    if not name:
        return jsonify({"error": "Query parameter 'name' is required"}), 400

    cache_key = f"search_patient_{name}"
    cached_data = get_cache(cache_key)
    if cached_data:
        return jsonify(cached_data), 200

    patients = (
        Patient.query
        .join(Patient.user)
        .filter(User.username.ilike(f"%{name}%"))
        .all()
    )

    result = [
        {
            "patient_id": p.id,
            "username":   p.user.username,
            "name":       p.name,
            "age":        p.age,
            "gender":     p.gender,
            "contact":    p.contact,
            "email":      p.email,
        }
        for p in patients
    ]
    set_cache(cache_key, result)
    return jsonify(result), 200


@app.route("/admin/appointments")
@role_required("admin")
def admin_appointments():
    """Return all appointments."""
    appointments = Appointment.query.all()
    result = [
        {
            "appointment_id": a.id,
            "doctor_id":      a.doctor_id,
            "patient_id":     a.patient_id,
            "date":           a.date.isoformat(),
            "time":           a.time.strftime("%H:%M"),
            "status":         a.status,
        }
        for a in appointments
    ]
    return jsonify(result), 200


@app.route("/admin/blacklist-user/<int:user_id>", methods=["DELETE"])
@role_required("admin")
def admin_blacklist_user(user_id):
    """Deactivate a user account."""
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    user.is_active = False
    
    # Sync active status for doctors, as they have a separate field
    if user.role == "doctor" and user.doctor:
        user.doctor.active_status = False
        
    db.session.commit()
    
    delete_cache("doctors_list")
    
    return jsonify({"message": f"User '{user.username}' has been deactivated"}), 200



# ── Doctor routes ─────────────────────────────────────────────────────────────
@app.route("/doctor/appointments")
@role_required("doctor")
def doctor_appointments():
    """Return all appointments for the logged-in doctor."""
    doctor = Doctor.query.filter_by(user_id=session["user_id"]).first()
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404

    result = [
        {
            "appointment_id": a.id,
            "patient_name":   a.patient.name,
            "date":           a.date.isoformat(),
            "time":           a.time.strftime("%H:%M"),
            "status":         a.status,
        }
        for a in doctor.appointments
    ]
    return jsonify(result), 200


@app.route("/doctor/update-availability", methods=["PUT"])
@role_required("doctor")
def doctor_update_availability():
    """Update the logged-in doctor's availability string."""
    doctor = Doctor.query.filter_by(user_id=session["user_id"]).first()
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404

    data = request.get_json(silent=True) or {}
    availability = data.get("availability")
    if availability is None:
        return jsonify({"error": "'availability' field is required"}), 400

    doctor.availability = availability
    db.session.commit()
    delete_cache("doctors_list")
    return jsonify({"message": "Availability updated successfully"}), 200


@app.route("/doctor/add-treatment", methods=["POST"])
@role_required("doctor")
def doctor_add_treatment():
    """Create a Treatment record for an appointment owned by this doctor."""
    doctor = Doctor.query.filter_by(user_id=session["user_id"]).first()
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404

    data = request.get_json(silent=True) or {}
    appointment_id = data.get("appointment_id")
    if not appointment_id:
        return jsonify({"error": "'appointment_id' is required"}), 400

    appointment = Appointment.query.get(appointment_id)
    if not appointment or appointment.doctor_id != doctor.id:
        return jsonify({"error": "Appointment not found or not assigned to you"}), 404

    if appointment.treatment:
        return jsonify({"error": "Treatment already exists for this appointment"}), 409

    treatment = Treatment(
        appointment_id=appointment.id,
        diagnosis=data.get("diagnosis"),
        prescription=data.get("prescription"),
        notes=data.get("notes"),
    )
    if data.get("next_visit"):
        try:
            from datetime import date as dt_date
            treatment.next_visit = dt_date.fromisoformat(data["next_visit"])
        except ValueError:
            return jsonify({"error": "Invalid next_visit date format. Use YYYY-MM-DD."}), 400

    db.session.add(treatment)
    db.session.commit()
    return jsonify({"message": "Treatment added successfully"}), 201


@app.route("/doctor/complete-appointment/<int:appointment_id>", methods=["PUT"])
@role_required("doctor")
def doctor_complete_appointment(appointment_id):
    """Mark an appointment as Completed."""
    doctor = Doctor.query.filter_by(user_id=session["user_id"]).first()
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404

    appointment = Appointment.query.get(appointment_id)
    if not appointment or appointment.doctor_id != doctor.id:
        return jsonify({"error": "Appointment not found or not assigned to you"}), 404

    appointment.status = "Completed"
    db.session.commit()
    return jsonify({"message": "Appointment marked as Completed"}), 200


@app.route("/doctor/treatments")
@role_required("doctor")
def doctor_treatments():
    """Return all treatments belonging to this doctor's appointments."""
    doctor = Doctor.query.filter_by(user_id=session["user_id"]).first()
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404

    treatments = (
        Treatment.query
        .join(Treatment.appointment)
        .join(Appointment.patient)
        .filter(Appointment.doctor_id == doctor.id)
        .all()
    )

    result = [
        {
            "treatment_id":   t.id,
            "appointment_id": t.appointment_id,
            "patient_name":   t.appointment.patient.name,
            "diagnosis":      t.diagnosis,
            "prescription":   t.prescription,
            "notes":          t.notes,
            "next_visit":     t.next_visit.isoformat() if t.next_visit else None,
        }
        for t in treatments
    ]
    return jsonify(result), 200


# ── Patient routes ─────────────────────────────────────────────────────────────
@app.route("/patient/doctors")
@role_required("patient")
def patient_list_doctors():
    """Return all active doctors with their department and availability."""
    cache_key = "doctors_list"
    cached_data = get_cache(cache_key)
    if cached_data:
        return jsonify(cached_data), 200

    doctors = (
        Doctor.query
        .join(Doctor.user)
        .join(Doctor.department)
        .filter(Doctor.active_status == True)
        .all()
    )
    result = [
        {
            "doctor_id":   d.id,
            "doctor_name": d.user.username,
            "department":  d.department.name,
            "availability": d.availability,
        }
        for d in doctors
    ]
    set_cache(cache_key, result)
    return jsonify(result), 200


@app.route("/patient/book-appointment", methods=["POST"])
@role_required("patient")
def patient_book_appointment():
    """Book an appointment with a doctor."""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    data = request.get_json(silent=True) or {}
    required = ["doctor_id", "date", "time"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    if not Doctor.query.get(data["doctor_id"]):
        return jsonify({"error": "Doctor not found"}), 404

    try:
        from datetime import date as dt_date, datetime
        appt_date = dt_date.fromisoformat(data["date"])
        appt_time = datetime.strptime(data["time"], "%H:%M").time()
    except ValueError:
        return jsonify({"error": "Invalid date (YYYY-MM-DD) or time (HH:MM) format"}), 400

    existing = Appointment.query.filter_by(
        doctor_id=data["doctor_id"],
        date=appt_date,
        time=appt_time
    ).first()

    if existing:
        return jsonify({"error": "Doctor already has an appointment at this time"}), 409

    appointment = Appointment(
        doctor_id=int(data["doctor_id"]),
        patient_id=patient.id,
        date=appt_date,
        time=appt_time,
        status="Booked",
    )
    db.session.add(appointment)
    db.session.commit()
    delete_cache("admin_dashboard")
    return jsonify({"message": "Appointment booked successfully", "appointment_id": appointment.id}), 201


@app.route("/patient/my-appointments")
@role_required("patient")
def patient_my_appointments():
    """Return all appointments belonging to the logged-in patient."""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    result = [
        {
            "appointment_id": a.id,
            "doctor_name":    a.doctor.user.username,
            "department":     a.doctor.department.name,
            "date":           a.date.isoformat(),
            "time":           a.time.strftime("%H:%M"),
            "status":         a.status,
        }
        for a in patient.appointments
    ]
    return jsonify(result), 200


@app.route("/patient/export-appointments", methods=["POST"])
@role_required("patient")
def patient_export_appointments():
    """Trigger an async CSV export of the given patient's appointments."""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    from backend.tasks.export_tasks import export_patient_csv
    export_patient_csv.delay(patient.id)

    return jsonify({"message": "Export started. You will be notified when ready."}), 200

from flask import send_file
import os

@app.route("/patient/download-export", methods=["GET"])
@role_required("patient")
def patient_download_export():
    """Download the generated CSV file. Generates synchronously if not found!"""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404
        
    filename = f"patient_{patient.id}.csv"
    filepath = os.path.abspath(os.path.join(os.getcwd(), filename))
    
    if not os.path.exists(filepath):
        # Generate the CSV instantly if not processed by async job yet or if empty
        import csv
        with open(filepath, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["user_id", "username", "consulting_doctor", "appointment_date", "diagnosis", "treatment", "next_visit"])
            
            for appt in patient.appointments:
                doc_name = appt.doctor.user.username if appt.doctor.user else "Unknown"
                diagnosis = ""
                treatment_info = ""
                next_visit = ""
                if appt.treatment:
                    diagnosis = appt.treatment.diagnosis or ""
                    treatment_info = appt.treatment.prescription or ""
                    if appt.treatment.next_visit:
                        next_visit = appt.treatment.next_visit.isoformat()
                
                writer.writerow([
                    patient.user.id, 
                    patient.user.username, 
                    doc_name, 
                    appt.date.isoformat(), 
                    diagnosis, 
                    treatment_info, 
                    next_visit
                ])
                
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True, download_name=filename)
    else:
        return jsonify({"error": "Export failed to generate."}), 500

@app.route("/patient/cancel-appointment/<int:appointment_id>", methods=["DELETE"])
@role_required("patient")
def patient_cancel_appointment(appointment_id):
    """Cancel an appointment owned by this patient."""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    appointment = Appointment.query.get(appointment_id)
    if not appointment or appointment.patient_id != patient.id:
        return jsonify({"error": "Appointment not found or not yours"}), 404

    if appointment.status == "Cancelled":
        return jsonify({"error": "Appointment is already cancelled"}), 409

    appointment.status = "Cancelled"
    db.session.commit()
    delete_cache("admin_dashboard")
    return jsonify({"message": "Appointment cancelled successfully"}), 200


@app.route("/export", methods=["GET"])
@role_required("patient")
def export_csv_api():
    """Async trigger for exporting patient appointments to CSV."""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    try:
        from backend.tasks.export_tasks import export_patient_csv
        task_result = export_patient_csv.delay(patient.id)
        return jsonify({
            "message": "Export started",
            "task_id": task_result.id
        }), 200
    except Exception as e:
        return jsonify({"error": f"Failed to start export task: {str(e)}"}), 500


@app.route("/patient/reschedule-appointment/<int:appointment_id>", methods=["PUT"])
@role_required("patient")
def patient_reschedule_appointment(appointment_id):
    """Reschedule an appointment owned by this patient."""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    appointment = Appointment.query.get(appointment_id)
    if not appointment or appointment.patient_id != patient.id:
        return jsonify({"error": "Appointment not found or not yours"}), 404

    if appointment.status == "Cancelled":
        return jsonify({"error": "Cannot reschedule a cancelled appointment"}), 409
    if appointment.status == "Completed":
        return jsonify({"error": "Cannot reschedule a completed appointment"}), 409

    data = request.get_json(silent=True) or {}
    try:
        from datetime import date as dt_date, datetime
        if "date" in data:
            appointment.date = dt_date.fromisoformat(data["date"])
        if "time" in data:
            appointment.time = datetime.strptime(data["time"], "%H:%M").time()
    except ValueError:
        return jsonify({"error": "Invalid date (YYYY-MM-DD) or time (HH:MM) format"}), 400

    # Check for double booking at new slot
    existing = Appointment.query.filter(
        Appointment.doctor_id == appointment.doctor_id,
        Appointment.date == appointment.date,
        Appointment.time == appointment.time,
        Appointment.id != appointment_id
    ).first()
    if existing:
        return jsonify({"error": "Doctor already has an appointment at this time"}), 409

    db.session.commit()
    return jsonify({"message": "Appointment rescheduled successfully"}), 200


@app.route("/patient/update-profile", methods=["PUT"])
@role_required("patient")
def patient_update_profile():
    """Update the logged-in patient's profile."""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data:
        patient.name = data["name"]
    if "age" in data:
        patient.age = int(data["age"])
    if "gender" in data:
        if data["gender"] not in ("Male", "Female", "Other"):
            return jsonify({"error": "gender must be Male, Female, or Other"}), 400
        patient.gender = data["gender"]
    if "contact" in data:
        patient.contact = data["contact"]
    if "email" in data:
        patient.email = data["email"]
    db.session.commit()
    return jsonify({"message": "Profile updated successfully"}), 200


@app.route("/patient/profile", methods=["GET"])
@role_required("patient")
def patient_get_profile():
    """Return the logged-in patient's profile."""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404
    return jsonify({
        "name": patient.name,
        "age": patient.age,
        "gender": patient.gender,
        "contact": patient.contact,
        "email": patient.email,
    }), 200


@app.route("/patient/prescriptions")
@role_required("patient")
def patient_prescriptions():
    """Return all treatment records for the logged-in patient."""
    patient = Patient.query.filter_by(user_id=session["user_id"]).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    treatments = (
        Treatment.query
        .join(Treatment.appointment)
        .filter(Appointment.patient_id == patient.id)
        .all()
    )
    result = [
        {
            "treatment_id":    t.id,
            "appointment_id":  t.appointment_id,
            "doctor_name":     t.appointment.doctor.user.username,
            "department":      t.appointment.doctor.department.name,
            "date":            t.appointment.date.isoformat(),
            "diagnosis":       t.diagnosis,
            "prescription":    t.prescription,
            "notes":           t.notes,
            "next_visit":      t.next_visit.isoformat() if t.next_visit else None,
        }
        for t in treatments
    ]
    return jsonify(result), 200


@app.route("/admin/doctors")
@role_required("admin")
def admin_list_doctors():
    """Return all doctors for admin management."""
    doctors = Doctor.query.join(Doctor.user).join(Doctor.department).all()
    result = [
        {
            "doctor_id":     d.id,
            "user_id":       d.user_id,
            "username":      d.user.username,
            "department":    d.department.name,
            "department_id": d.department_id,
            "availability":  d.availability,
            "active_status": d.active_status,
        }
        for d in doctors
    ]
    return jsonify(result), 200


@app.route("/admin/patients")
@role_required("admin")
def admin_list_patients():
    """Return all patients for admin management."""
    patients = Patient.query.join(Patient.user).all()
    result = [
        {
            "patient_id": p.id,
            "user_id":    p.user_id,
            "username":   p.user.username,
            "name":       p.name,
            "age":        p.age,
            "gender":     p.gender,
            "contact":    p.contact,
            "email":      p.email,
            "is_active":  p.user.is_active,
        }
        for p in patients
    ]
    return jsonify(result), 200


@app.route("/doctor/cancel-appointment/<int:appointment_id>", methods=["PUT"])
@role_required("doctor")
def doctor_cancel_appointment(appointment_id):
    """Mark an appointment as Cancelled (by doctor)."""
    doctor = Doctor.query.filter_by(user_id=session["user_id"]).first()
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404

    appointment = Appointment.query.get(appointment_id)
    if not appointment or appointment.doctor_id != doctor.id:
        return jsonify({"error": "Appointment not found or not assigned to you"}), 404

    appointment.status = "Cancelled"
    db.session.commit()
    return jsonify({"message": "Appointment marked as Cancelled"}), 200


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True)
