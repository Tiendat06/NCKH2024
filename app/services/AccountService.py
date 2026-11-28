from app.models.Account import AccountModel
from app.models.User import UserModel
from app.services.pagination import paginate


class AccountService:
    def __init__(self):
        self.account = AccountModel()
        self.user = UserModel()

    def is_regular_user(self, acc_id):
        """True nếu tài khoản có role ROL0000002 (nhân viên thường, không được vào trang quản trị).

        Giống AccountModel.checkRole() nhưng nhận acc_id thay vì đọc session; không có tài khoản thì ném
        AttributeError như cũ (route quản trị khi chưa đăng nhập rơi vào trang lỗi).
        """
        return self.account.findAccountByAccId(acc_id)._role_id == 'ROL0000002'

    def new_account_ids(self):
        """(user_id, acc_id) kế tiếp cho một tài khoản mới."""
        return self.user.AUTO_USE_ID(), self.account.AUTO_ACC_ID()

    def list_accounts(self, pages, per_page=10):
        acc_data = self.user.get_account()
        acc_list, user_list = [], []
        if acc_data:
            acc_list, user_list, _ = acc_data
        items_on_page, total_pages = paginate(list(zip(acc_list, user_list)), pages, per_page)
        return {'zip_data': items_on_page, 'total_pages': total_pages}

    def update_role(self, role_name, acc_id):
        self.account.updateRole(role_name, acc_id)

    def reset_password(self, acc_id):
        self.user.resetPassword(acc_id)
