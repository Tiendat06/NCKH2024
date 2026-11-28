from app.models.Patient import PatientModel


class SiteService:
    def __init__(self):
        self.patient_model = PatientModel()

    def medical_record_by_pid(self, pid):
        """Hồ sơ khám của bệnh nhân theo PID cho trang công khai. Trả về None nếu không có bệnh nhân."""
        patient = self.patient_model.getPatientByPID(pid)
        if patient is None:
            return None
        medical_record_list, user_list = self.patient_model.view_medical_record(patient['patient_id'])
        return {'patient_name': patient['name'], 'medical_record_list': list(zip(medical_record_list, user_list))}
