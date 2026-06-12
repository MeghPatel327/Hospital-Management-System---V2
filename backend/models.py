from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.Enum("admin", "doctor", "patient", name="user_roles"), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    doctor = db.relationship("Doctor", backref="user", uselist=False)
    patient = db.relationship("Patient", backref="user", uselist=False)

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class Doctor(db.Model):
    __tablename__ = "doctor"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("department.id"), nullable=False)
    availability = db.Column(db.String(500), nullable=True)  # JSON-like string for next 7 days
    active_status = db.Column(db.Boolean, default=True, nullable=False)

    appointments = db.relationship("Appointment", backref="doctor", lazy=True)

    def __repr__(self):
        return f"<Doctor user_id={self.user_id} dept_id={self.department_id}>"


class Patient(db.Model):
    __tablename__ = "patient"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.Enum("Male", "Female", "Other", name="gender_types"), nullable=False)
    contact = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)

    appointments = db.relationship("Appointment", backref="patient", lazy=True)

    def __repr__(self):
        return f"<Patient {self.name}, Age {self.age}>"


class Department(db.Model):
    __tablename__ = "department"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)

    doctors = db.relationship("Doctor", backref="department", lazy=True)

    def __repr__(self):
        return f"<Department {self.name}>"


class Appointment(db.Model):
    __tablename__ = "appointment"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor.id"), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time, nullable=False)
    status = db.Column(
        db.Enum("Booked", "Completed", "Cancelled", name="appointment_status"),
        default="Booked",
        nullable=False,
    )

    treatment = db.relationship("Treatment", backref="appointment", uselist=False)

    def __repr__(self):
        return f"<Appointment {self.id} - {self.status}>"


class Treatment(db.Model):
    __tablename__ = "treatment"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointment.id"), nullable=False)
    diagnosis = db.Column(db.Text, nullable=True)
    prescription = db.Column(db.Text, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    next_visit = db.Column(db.Date, nullable=True)

    def __repr__(self):
        return f"<Treatment for Appointment {self.appointment_id}>"
