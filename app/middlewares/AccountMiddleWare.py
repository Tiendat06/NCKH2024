from app.controllers.AccountController import AccountController


class AccountMiddleWare:
    """Chuyển tiếp route -> AccountController, chưa có logic (chỗ để thêm kiểm tra chung cho domain account)."""

    def __init__(self):
        self.controller = AccountController()

    def index(self, pages):
        return self.controller.index(pages)

    def updateRole(self, role_name, acc_id):
        return self.controller.updateRole(role_name, acc_id)

    def resetPassword(self, acc_id):
        return self.controller.resetPassword(acc_id)
