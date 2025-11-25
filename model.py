from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)

    appointments = db.relationship('Appointment', back_populates='patient',lazy=True,cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Patient {self.username}>'


class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    specialization = db.Column(db.String(150), nullable=False)
    experience = db.Column(db.Integer, nullable=True)

    appointments = db.relationship('Appointment', back_populates='doctor', lazy=True,cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Doctor {self.username}>'


class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    description = db.Column(db.String(500), nullable=False)

    appointments = db.relationship('Appointment', back_populates='department', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Department {self.name}>'


class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=True)
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=False)

    
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(20), default='scheduled')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    
    patient = db.relationship("Patient", back_populates="appointments")
    doctor = db.relationship("Doctor", back_populates="appointments")
    department = db.relationship("Department", back_populates="appointments")

    def __repr__(self):
        return f'<Appointment {self.id} - {self.date} {self.time}>'


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)

    def __repr__(self):
        return f'<Admin {self.username}>'