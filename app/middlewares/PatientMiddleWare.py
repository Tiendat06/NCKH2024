from app.controllers.PatientController import PatientController


class PatientMiddleWare:
    """Chuyển tiếp route -> PatientController, chưa có logic (chỗ để thêm kiểm tra chung cho domain patient)."""

    def __init__(self):
        self.controller = PatientController()

    def index(self, pages):
        return self.controller.index(pages)

    def edit_patient(self):
        return self.controller.edit_patient()

    def delete_patient(self):
        return self.controller.delete_patient()

    def view_medical_record(self):
        return self.controller.view_medical_record()

    def login_patient(self):
        return self.controller.login_patient()

    def view_patient(self):
        """Tên cũ của login_patient, vẫn được giữ cho code gọi sẵn."""
        return self.login_patient()
