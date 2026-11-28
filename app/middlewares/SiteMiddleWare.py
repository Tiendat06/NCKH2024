from app.controllers.SiteController import SiteController


class SiteMiddleWare:
    """Chuyển tiếp route -> SiteController, chưa có logic (chỗ để thêm kiểm tra chung cho domain site)."""

    def __init__(self):
        self.controller = SiteController()

    def index(self):
        return self.controller.index()

    def home(self):
        return self.controller.home()

    def home_medical_record(self):
        return self.controller.home_medical_record()
