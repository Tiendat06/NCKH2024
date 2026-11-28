import cloudinary.uploader

from app.models.Account import Account, AccountModel
from app.models.User import User, UserModel
from app.services.AccountService import AccountService

DEFAULT_IMG = 'https://res.cloudinary.com/dervs0fx5/image/upload/v1709054146/cl0hmsqdjl1lwnahek0i.png'


class UserService:
    def __init__(self):
        self.user = UserModel()
        self.account = AccountModel()
        self.account_service = AccountService()

    def require_account(self, acc_id):
        """Chốt của add/edit/delete: chưa đăng nhập (không có tài khoản) thì ném AttributeError như checkRole() cũ.

        Kết quả role bị bỏ qua: nhân viên thường vẫn được gọi các API này (giữ nguyên hành vi hiện có).
        """
        self.account_service.is_regular_user(acc_id)

    def user_info(self, logged_in, user_name, user_img, acc_id, user_id):
        """Thông tin người dùng cho thanh điều hướng; chưa đăng nhập thì là Guest với role ROL0000002."""
        if logged_in:
            role_id = self.account.findAccountByAccId(acc_id)._role_id
        else:
            user_id = ''
            user_name = "Guest"
            user_img = DEFAULT_IMG
            role_id = 'ROL0000002'
        return {'user_name': user_name, 'user_img': user_img, 'role_id': role_id, 'user_id': user_id}

    def list_users(self, pages, per_page=8):
        start = (pages - 1) * per_page
        end = start + per_page

        user_data = self.user.get_account()
        user_list = []
        if user_data:
            acc_list, user_list, role_list = user_data
        # Không có dữ liệu thì acc_list chưa được gán và dòng dưới ném lỗi (giữ nguyên hành vi cũ).
        zip_data_list = list(zip(acc_list, user_list, role_list))
        total_pages = (len(zip_data_list) + per_page - 1) // per_page
        return {'zip_data': zip_data_list[start: end], 'total_pages': total_pages}

    def new_account_ids(self):
        return self.account_service.new_account_ids()

    def add_user(self, ids, data):
        user_id, acc_id = ids

        name = data.get('name')
        gender = data.get('gender')
        email = data.get('email')
        dob = data.get('dob')
        phone = data.get('phone')

        if not all([name, gender, email, dob, phone]):
            return 'Please fill out all fields !'
        if self.user.checkEmailIsContain(email):
            return 'Your email has been contained !'

        user = User('', user_id, acc_id, name, gender, email, dob, phone, DEFAULT_IMG)
        account = Account('', '', email, acc_id, 'ROL0000002')
        self.user.createAccount(user, account)
        return 'Add Successfully !'

    def edit_user(self, data):
        name = data.get('name')
        gender = data.get('gender')
        email = data.get('email')
        tmp_email = data.get('tmp_email')
        dob = data.get('dob')
        phone = data.get('phone')
        user_id = data.get('user_id')
        acc_id = data.get('acc_id')
        img = data.get('img')

        if not all([name, gender, email, dob, phone]):
            return 'You must to fill out all fields except avatar !'
        if self.user.checkEmailIsContain(email) and email != tmp_email:
            return 'Your email has been contained !'

        user = User('', user_id, acc_id, name, gender, email, dob, phone, img)
        if not user:
            return 'Edit failed !'
        if not self.user.edit_user(user):
            return 'Edit failed !'
        return 'Edit successfully !'

    def delete_user(self, id):
        # UserModel.delete_user luôn trả chuỗi khác rỗng nên nhánh None (khoá 'fali' gõ nhầm của code cũ) không
        # chạy tới; user_id không tồn tại thì model ném AttributeError (trang lỗi). Giữ nguyên hành vi.
        if not self.user.delete_user(id):
            return None
        return 'Delete successfully !'

    def profile(self, email):
        user = self.user.get_user_by_email(email)
        # Không tìm thấy user (vd. vừa đổi email ở trang hồ sơ, session vẫn giữ email cũ) thì dòng này ném
        # AttributeError và route trả trang lỗi, như trước khi tách service.
        print(user._gender)
        return user

    def edit_personal_information(self, form, img_file, current_img):
        """Sửa hồ sơ của chính người dùng. Trả về (thông điệp, đã lưu?, URL ảnh đại diện).

        Ảnh mới được upload lên Cloudinary trước khi kiểm tra form, như code cũ.
        """
        fullname = form.get('fullname')
        gender = form.get('gender')
        email = form.get('email')
        phone = form.get('phone')
        dob = form.get('dob')
        tmp_email = form.get('tmp_email')
        user_id = form.get('user_id')
        acc_id = form.get('acc_id')

        img_url = current_img if img_file is None else cloudinary.uploader.upload(img_file)['secure_url']

        if not all([fullname, gender, email, dob, phone]):
            return 'You must to fill out all fields except avatar !', False, img_url
        if self.user.checkEmailIsContain(email) and email != tmp_email:
            return 'Your email has been contained !', False, img_url
        user = User('', user_id, acc_id, fullname, gender, email, dob, phone, img_url)
        if not user:
            return 'Edit failed !', False, img_url
        if not self.user.edit_user(user):
            return 'Edit failed !', False, img_url
        return 'Edit successfully !', True, img_url

    def change_password(self, acc_id, form):
        """TD-001: mật khẩu vẫn lưu và so sánh dạng plaintext (không mở rộng pattern này ở chỗ khác)."""
        current_pwd = form.get('currentPwd')
        new_pwd = form.get('newPwd')
        verify_pwd = form.get('verifyPwd')
        if not self.account.checkPwdIsCorrectByUserId(acc_id, current_pwd):
            return 'Edit failed !'
        if new_pwd != verify_pwd:
            return 'New Password is not similar to Verify Password'
        self.account.updatePwd(acc_id, new_pwd)
        return 'Edit successfully !'
