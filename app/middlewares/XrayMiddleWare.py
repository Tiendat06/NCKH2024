from app.controllers.XrayController import XrayController


class XrayMiddleWare:
    """Chuyển tiếp route -> XrayController, chưa có logic (chỗ để thêm kiểm tra chung cho domain xray)."""

    def __init__(self):
        self.controller = XrayController()

    def load_data(self, app):
        return self.controller.load_data(app)

    def load_data_ajax(self, app):
        return self.controller.load_data_ajax(app)

    def sendImg(self):
        return self.controller.sendImg()

    def saveRecord(self):
        return self.controller.saveRecord()

    def show_body_target(self):
        return self.controller.show_body_target()

    def uploadRatio(self):
        return self.controller.uploadRatio()

    def uploadContours(self):
        return self.controller.uploadContours()

    def combine_body_target(self):
        return self.controller.combine_body_target()
