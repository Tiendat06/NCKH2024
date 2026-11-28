from flask import request, render_template, jsonify
from app.services.PatientService import PatientService


class PatientController:
    def __init__(self):
        self.service = PatientService()

    # [GET] /patient
    def index(self, pages):
        pages = int(pages)
        data = self.service.list_patients(pages)
        return render_template("index.html", content='index', page='patient', patient_list=data['patient_list'],
                               total_pages=data['total_pages'], pages=pages)

    # [POST] /patient/edit
    def edit_patient(self):
        return jsonify(self.service.edit_patient(request.get_json()))

    # [POST] /patient/delete
    def delete_patient(self):
        return jsonify(self.service.delete_patient(request.get_json().get('id')))

    # [POST] /patient/medical_record
    def view_medical_record(self):
        data = request.get_json()
        return render_template("/patient/patient_medical_record.html", content='index', page='patient',
                               patient_name=data.get('name'),
                               medical_record_list=self.service.medical_records(data.get('patient_id')))

    # [POST] /patient/login
    def login_patient(self):
        return jsonify(self.service.login_patient(request.get_json().get('PID')))
