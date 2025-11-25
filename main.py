from flask import Flask, render_template, request, redirect, url_for, session, flash

from model import *

from datetime import datetime, date
from functools import wraps




app = Flask(__name__, template_folder='templates', static_folder='static') 

app.config['SECRET_KEY'] = "secrat_key"
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///project.sqlite"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()
    



@app.route('/')
def index():
    return render_template("index.html")



#patient ------------------------------------------------------------------------------------------------------

@app.route('/register', methods=['GET', 'POST'])
def register():
    message = ""

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if not username or not password or not confirm_password:
            message = "All fields are required"
            return render_template("pat_register.html", message=message)

        if password != confirm_password :
            message = "Passwords do not match"
            return render_template("pat_register.html", message=message)

        

        existing_user = Patient.query.filter_by(username=username).first()
        if existing_user :
            message = "Username already exists"
            return render_template("pat_register.html", message=message)

        new_patient = Patient(
            username=username,
            password=password
        )

        db.session.add(new_patient)
        db.session.commit()

        return redirect(url_for('pat_login'))

    return render_template("pat_register.html", message=message)

@app.route('/login', methods=['GET', 'POST'])
def pat_login():
    if request.method == 'POST':
        username = request.form["username"]
        password = request.form["password"]

        user = Patient.query.filter_by(username=username).first()
        
        if user and user.password == password:
            session['user_id'] = user.id
            session['username'] = user.username
            flash("Login Successful!")
            return redirect(url_for('patient_desh', patient_id=user.id))
        
        flash("Invalid username or password")


    return render_template("pat_login.html")

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            flash("please login first")
            return redirect(url_for('pat_login'))
        return f(*args, **kwargs)
    return decorated_function



@app.route("/logout")
def logout():
    session.clear()

    return redirect(url_for("pat_login"))



@app.route('/patient/dashboard/<int:patient_id>')
@login_required
def patient_desh(patient_id):
    patient = db.session.get(Patient, patient_id)

    if not patient:
        flash("patient not found")
        return redirect(url_for('pat_login'))

    departments = Department.query.all()
    appointments = Appointment.query.filter_by(
        patient_id=patient.id
    ).filter(
        Appointment.date >= date.today()
    ).order_by(Appointment.date).all()

    return render_template(
        "patient_desh.html",
        patient=patient,
        departments=departments,
        appointments=appointments
    )





@app.route('/patient-history')
@login_required
def patient_history():
    username = session.get('username')
    patient = Patient.query.filter_by(username=username).first()
    
    if not patient:
        flash("patient not found")
        return redirect(url_for('pat_login'))
    
    appointments = Appointment.query.filter_by(patient_id=patient.id).filter(
        Appointment.date < date.today()
    ).order_by(Appointment.date.desc()).all()
    
    return render_template('patient_history.html',  patient=patient, appointments=appointments)



@app.route('/book-appointment/<int:dept_id>/<int:patient_id>', methods=['GET', 'POST'])
@login_required
def book_appointment(dept_id, patient_id):

    patient = db.session.get(Patient, patient_id)
    if not patient:
        flash("patient not found")
        return redirect(url_for('pat_login'))

    department = db.session.get(Department, dept_id)
    if not department:
        flash("department not found ")
        return redirect(url_for('patient_desh', patient_id=patient_id))

    if request.method == 'POST':
        doctor_id = request.form.get('doctor_id')
        appointment_date = request.form.get('date')
        appointment_time = request.form.get('time')

        if not doctor_id or not appointment_date or not appointment_time:
            flash("All fields are required")
            doctors = Doctor.query.filter_by(specialization=department.name).all()
            return render_template('book_appointment.html',
                                   department=department,
                                   doctors=doctors,
                                   today=date.today().isoformat(),

                                   patient=patient)

        doctor = db.session.get(Doctor, doctor_id)
        if not doctor:
            flash("Invalid doctor selected")
            doctors = Doctor.query.filter_by(specialization=department.name).all()
            return render_template('book_appointment.html',
                                   department=department,
                                   doctors=doctors,
                                   today=date.today().isoformat(),
                                   patient=patient)

        existing_appointment = Appointment.query.filter_by(
            doctor_id=doctor_id,
            date=appointment_date,

            time=appointment_time
        ).first()

        if existing_appointment:
            flash("This time slot is already booked")
            doctors = Doctor.query.filter_by(specialization=department.name).all()
            return render_template('book_appointment.html',
                                   department=department,
                                   doctors=doctors,
                                   today=date.today().isoformat(),
                                   patient=patient)

        new_appointment = Appointment(
            patient_id=patient.id,
            doctor_id=doctor_id,
            department_id=dept_id,
            date=datetime.strptime(appointment_date, '%Y-%m-%d').date(),
            time=appointment_time,
            status='scheduled'
        )

        db.session.add(new_appointment)
        db.session.commit()

        flash("Appointment booked success")
        return redirect(url_for('patient_desh', patient_id=patient_id))

    doctors = Doctor.query.filter_by(specialization=department.name).all()

    return render_template('book_appointment.html',
                           department=department,
                           doctors=doctors,
                           today=date.today().isoformat(),
                           patient=patient)


@app.route('/appointment/reschedule/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
def reschedule_appointment(appointment_id):
    username = session.get('username')
    patient = Patient.query.filter_by(username=username).first()
    
    appointment = db.session.get(Appointment, appointment_id)
    
    if not appointment or appointment.patient_id != patient.id:
        flash("Appointment not found ")
        return redirect(url_for('patient_desh'))
    
    if request.method == 'POST':
        new_date = request.form.get('date')
        new_time = request.form.get('time')
        
        if not new_date or not new_time:
            flash("All fields are required")
            return render_template('reschedule_appointment.html', 
                                 appointment=appointment,
                                 today=date.today().isoformat())
        
        existing = Appointment.query.filter_by(
            doctor_id=appointment.doctor_id,
            date=new_date,
            time=new_time
        ).filter(Appointment.id != appointment_id).first()
        
        if existing:
            flash("This time slot is already booked")
            return render_template('reschedule_appointment.html', 
                                 appointment=appointment,
                                 today=date.today().isoformat())
        
        appointment.date = datetime.strptime(new_date, '%Y-%m-%d').date()
        appointment.time = new_time
        db.session.commit()
        
        flash("appointment rescheduled successfully")
        return redirect(url_for('patient_desh'))
    
    return render_template('reschedule_appointment.html', 
                         appointment=appointment,
                         today=date.today().isoformat())



@app.route('/appointment/cancel/<int:appointment_id>', methods=['POST'])
@login_required
def cancel_appointment(appointment_id):
    username = session.get('username')
    patient = Patient.query.filter_by(username=username).first()
    
    appointment = db.session.get(Appointment, appointment_id)
    
    if not appointment or appointment.patient_id != patient.id:
        flash("Appointment not found ")
        return redirect(url_for('patient_desh'))
    
    appointment.status = 'cancelled'
    db.session.commit()
    
    flash("Appointment cancelled successfully")
    return redirect(url_for('patient_desh', patient_id=patient.id))













#admin ------------------------------------------------------------------------------------------------------













#admin ------------------------------------------------------------------------------------------------------




@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            session['admin_id'] = 1
            session['username'] = username
            flash("Admin Login Successful!")
            return redirect(url_for('admin_dashboard'))
        
        flash("Invalid username or password")

    return render_template("admin_login.html") 


@app.route('/admin-dashboard')
def admin_dashboard():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    departments = Department.query.all()
    doctors = Doctor.query.all()
    patients = Patient.query.all()
    
    appointments = Appointment.query.filter(
        Appointment.date >= date.today()
    ).order_by(Appointment.date).all()
    
    return render_template('admin_dash.html',  
                         departments=departments,
                         doctors=doctors,
                         patients=patients,
                         appointments=appointments)


@app.route('/admin/add_department', methods=['GET', 'POST'])
def add_department():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
        
    if request.method == 'POST':
        dept_name = request.form.get('name')
        dept_description = request.form.get('description')
        
        if not dept_name or not dept_description:
            flash("Department name and description are required")
            return redirect(url_for('admin_dashboard'))
        
        existing_dept = Department.query.filter_by(name=dept_name).first()
        if existing_dept:
            flash("Department already exists")
            return redirect(url_for('admin_dashboard'))
        
        new_dept = Department(
            name=dept_name,
            description=dept_description
        )
        db.session.add(new_dept)
        db.session.commit()
        
        flash("Department added successfully!")
        return redirect(url_for('admin_dashboard'))
    
    return render_template('add_department.html')


@app.route('/admin/add_doctor', methods=['GET', 'POST'])
def admin_add_doctor():  
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        specialization = request.form.get('specialization')
        experience = request.form.get('experience')
        
        existing_doctor = Doctor.query.filter_by(username=username).first()
        if existing_doctor:
            flash("Doctor with this username already exists")
            return redirect(url_for('admin_add_doctor'))
        
        new_doctor = Doctor(
            username=username,
            password=password,
            specialization=specialization,
            experience= experience
        )
        db.session.add(new_doctor)
        db.session.commit()
        
        flash("Doctor added successfully!")
        return redirect(url_for('admin_dashboard'))
    
    return render_template('add_doctor.html')


@app.route('/admin/edit-doctor/<int:doctor_id>', methods=['GET', 'POST'])
def edit_doctor(doctor_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
        
    doctor = db.session.get(Doctor, doctor_id)
    if not doctor:
        flash("Doctor not found")
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        doctor.username = request.form.get('username')
        doctor.specialization = request.form.get('specialization')
        
        
        new_password = request.form.get('password')
        if new_password:
            doctor.password = new_password
        
        db.session.commit()
        flash("Doctor updated successfully!")
        return redirect(url_for('admin_dashboard'))
    
    return render_template('edit_doctor.html', doctor=doctor)


@app.route('/admin/edit-patient/<int:patient_id>', methods=['GET', 'POST'])
def edit_patient(patient_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
        
    patient = db.session.get(Patient, patient_id)
    if not patient:
        flash("Patient not found")
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        patient.username = request.form.get('username')
        
        
        new_password = request.form.get('password')
        if new_password:
            patient.password = new_password
        
        db.session.commit()
        flash("Patient updated successfully!")
        return redirect(url_for('admin_dashboard'))
    
    return render_template('edit_patient.html', patient=patient)


@app.route('/admin/search')
def admin_search():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
        
    query = request.args.get('query', '')
    search_results = []
    
    if query:
       
        doctors = Doctor.query.filter(
            Doctor.username.ilike(f'%{query}%') | 
            Doctor.specialization.ilike(f'%{query}%')
        ).all()
        
       
        patients = Patient.query.filter(
            Patient.username.ilike(f'%{query}%')
        ).all()
        
   
        for doctor in doctors:
            search_results.append({
                'id': doctor.id,
                'username': doctor.username,
                'specialization': doctor.specialization,
                'type': 'Doctor'
            })
        
        for patient in patients:
            search_results.append({
                'id': patient.id,
                'username': patient.username,
                'type': 'Patient'
            })
    
    departments = Department.query.all()
    doctors_list = Doctor.query.all()
    patients_list = Patient.query.all()
    appointments = Appointment.query.filter(Appointment.date >= date.today()).all()
    
    return render_template('admin_dash.html',
                         departments=departments,
                         doctors=doctors_list,
                         patients=patients_list,
                         appointments=appointments,
                         search_results=search_results,
                         search_query=query)


@app.route('/admin/all-appointments')
def view_all_appointments():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
        
    appointments = Appointment.query.order_by(Appointment.date.desc()).all()
    return render_template('all_appointments.html', appointments=appointments)


@app.route('/admin/delete-department/<int:dept_id>', methods=['POST'])
def delete_department(dept_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
        
    dept = db.session.get(Department, dept_id)
    if not dept:
        flash("Department not found")
        return redirect(url_for('admin_dashboard'))
    
    db.session.delete(dept)
    db.session.commit()
    flash("Department deleted successfully")
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/delete-doctor/<int:doctor_id>', methods=['POST'])
def delete_doctor(doctor_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
        
    doctor = db.session.get(Doctor, doctor_id)
    if not doctor:
        flash("Doctor not found")
        return redirect(url_for('admin_dashboard'))
    
    db.session.delete(doctor)
    db.session.commit()
    flash("Doctor deleted successfully")
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/delete-patient/<int:patient_id>', methods=['POST'])
def delete_patient(patient_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
        
    patient = db.session.get(Patient, patient_id)
    if not patient:
        flash("Patient not found")
        return redirect(url_for('admin_dashboard'))
    
    db.session.delete(patient)
    db.session.commit()
    flash("Patient deleted successfully")
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    session.pop('username', None)
    
    return redirect(url_for('admin_login'))
























#doctor ------------------------------------------------------------------------------------------------------




@app.route('/doctor-login', methods=['GET', 'POST'])
def doc_login():
    if request.method == 'POST':
        username = request.form["username"]
        password = request.form["password"]

        doctor = Doctor.query.filter_by(username=username).first()
        
        if doctor and doctor.password == password:
            session['doctor_id'] = doctor.id
            session['username'] = doctor.username
            flash("Doctor login successful")
            return redirect(url_for('doctor_dashboard', doctor_id=doctor.id))
        
        flash("Invalid username or password")

    return render_template("doc_login.html")


@app.route('/doctor/dashboard/<int:doctor_id>')
def doctor_dashboard(doctor_id):
    doctor = db.session.get(Doctor, doctor_id)
    
    if not doctor:
        flash("Doctor not found")
        return redirect(url_for('doc_login'))
    
 
    appointments = Appointment.query.filter_by(
        doctor_id=doctor.id
    ).filter(
        Appointment.date >= date.today()
    ).order_by(Appointment.date).all()
    

    patient_ids = [appt.patient_id for appt in appointments]
    patients = Patient.query.filter(Patient.id.in_(patient_ids)).all() if patient_ids else []
    
    return render_template('doctor_desh.html',
                         doctor=doctor,
                         appointments=appointments,
                         patients=patients)


@app.route('/doctor/appointment/<int:appointment_id>/update-treatment', methods=['GET', 'POST'])
def update_treatment(appointment_id):
    appointment = db.session.get(Appointment, appointment_id)
    
    if not appointment:
        flash("Appointment not found")
        return redirect(url_for('doctor_dashboard', doctor_id=session.get('doctor_id')))
    
    if request.method == 'POST':
        diagnosis = request.form.get('diagnosis')
        treatment = request.form.get('treatment')
        prescription = request.form.get('prescription')
        
        if diagnosis or treatment or prescription:
            
            appointment.notes = f"Diagnosis: {diagnosis}\nTreatment: {treatment}\nPrescription: {prescription}"
            db.session.commit()
            flash("Treatment details updated successfully")
            return redirect(url_for('doctor_dashboard', doctor_id=session.get('doctor_id')))
    
    return render_template('update_treatment.html', appointment=appointment)


@app.route('/doctor/appointment/<int:appointment_id>/complete', methods=['POST'])
def mark_appointment_complete(appointment_id):
    appointment = db.session.get(Appointment, appointment_id)
    
    if not appointment:
        flash("Appointment not found")
        return redirect(url_for('doctor_dashboard', doctor_id=session.get('doctor_id')))
    
    appointment.status = 'completed'
    db.session.commit()
    flash("appointment marked as completed ")
    return redirect(url_for('doctor_dashboard', doctor_id=session.get('doctor_id')))


@app.route('/doctor/appointment/<int:appointment_id>/cancel', methods=['POST'])
def cancel_doctor_appointment(appointment_id):
    appointment = db.session.get(Appointment, appointment_id)
    
    if not appointment:
        flash("Appointment not found")
        return redirect(url_for('doctor_dashboard', doctor_id=session.get('doctor_id')))
    
    appointment.status = 'cancelled'
    db.session.commit()
    flash("Appointment cancelled!")
    return redirect(url_for('doctor_dashboard', doctor_id=session.get('doctor_id')))



@app.route('/doctor/<int:doctor_id>/availability', methods=['GET', 'POST'])
def doctor_availability(doctor_id):
    session_doctor_id = session.get('doctor_id')
    
    if not session_doctor_id:
        flash("Please login first")
        return redirect(url_for('doc_login'))
    
    doctor = db.session.get(Doctor, doctor_id)
    
    if request.method == 'POST':
        
        flash("availability updated for next 7 ")
        return redirect(url_for('doctor_dashboard', doctor_id=doctor_id))
    
    return render_template('doctor_availability.html', doctor=doctor)



  


@app.route('/patient/<int:patient_id>/treatment-history')
def patient_treatment_history(patient_id):
    patient = db.session.get(Patient, patient_id)
    
    if not patient:
        flash("Patient not found ")
        return redirect(url_for('doctor_dashboard', doctor_id=session.get('doctor_id')))
    
    
    appointments = Appointment.query.filter_by(patient_id=patient_id).all()
    
    return render_template('patient_treatment_history.html', 
                         patient=patient, 
                         appointments=appointments)


@app.route('/doctor/logout')
def doc_logout():
    session.pop('doctor_id', None)
    session.pop('username', None)
    
    return redirect(url_for('doc_login'))









if __name__ == '__main__':
    app.run(debug=True)