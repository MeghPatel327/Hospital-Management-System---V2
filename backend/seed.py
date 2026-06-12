import os
import sys
# Ensure the parent directory is in sys.path so 'backend' module is discoverable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app import app, db
from backend.models import User, Patient, Department
from werkzeug.security import generate_password_hash

with app.app_context():

    user = User.query.filter_by(username="patient1").first()
    if not user:
        user = User(
            username="patient1",
            password=generate_password_hash("123"),
            role="patient"
        )
        db.session.add(user)
        db.session.commit()
        print("Patient user created: patient1 / 123")

    if not Patient.query.filter_by(user_id=user.id).first():
        patient_profile = Patient(
            user_id=user.id,
            name="Test Patient",
            age=25,
            gender="Male",
            contact="9999999999"
        )
        db.session.add(patient_profile)
        db.session.commit()
        print("Patient profile created for patient1")