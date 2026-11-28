from app.controllers.UserController import UserController


class UserMiddleWare:
    """Chuyển tiếp route -> UserController, chưa có logic (chỗ để thêm kiểm tra chung cho domain user)."""

    def __init__(self):
        self.controller = UserController()

    def get_user_info(self):
        return self.controller.get_user_info()

    def index(self, pages):
        return self.controller.index(pages)

    def add_user(self):
        return self.controller.add_user()

    def edit_user(self):
        return self.controller.edit_user()

    def delete_user(self):
        return self.controller.delete_user()

    def user_profile(self):
        return self.controller.user_profile()

    def edit_personal_information(self):
        return self.controller.edit_personal_information()

    def change_pwd(self):
        return self.controller.change_pwd()
