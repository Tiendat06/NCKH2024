from flask import render_template, session, redirect, request
from app.services.SiteService import SiteService


class SiteController:
    def __init__(self):
        self.service = SiteService()

    # [GET] /
    def index(self):
        if 'account' not in session:
            return redirect('/home')
        return render_template("index.html", content='index', page='index')

    # [GET] /home
    def home(self):
        if 'account' in session:
            return redirect('/')
        return render_template("index.html", content='home')

    # [POST, AJAX] /home/medical_record
    def home_medical_record(self):
        record = self.service.medical_record_by_pid(request.get_json().get('Pid'))
        if record is None:
            return render_template("/home/home_patient_record.html", patient_name='', medical_record_list=[])
        return render_template("/home/home_patient_record.html", patient_name=record['patient_name'],
                               medical_record_list=record['medical_record_list'])
