from app.controllers.LogController import LogController


class LogMiddleWare:
    """Chuyển tiếp route -> LogController, chưa có logic (chỗ để thêm kiểm tra chung cho domain log)."""

    def __init__(self):
        self.controller = LogController()

    def loginByGoogle(self, flow):
        return self.controller.loginByGoogle(flow)

    def login(self):
        return self.controller.login()

    def callback(self, flow, GOOGLE_CLIENT_ID):
        return self.controller.callback(flow, GOOGLE_CLIENT_ID)

    def protected_area(self):
        return self.controller.protected_area()

    def loginPost(self):
        return self.controller.loginPost()

    def logout(self):
        return self.controller.logout()

    def register(self):
        return self.controller.register()

    def registerPost(self, app):
        return self.controller.registerPost(app)

    def confirm_email(self, token):
        return self.controller.confirm_email(token)
