import os
from datetime import datetime

import cachecontrol
import google.auth.transport.requests
import requests
from dotenv import load_dotenv
from flask_mail import Message, Mail
from google.oauth2 import id_token
from itsdangerous import URLSafeTimedSerializer

from app.models.Account import Account, AccountModel
from app.models.User import User, UserModel
from app.services.AccountService import AccountService

load_dotenv()

DEFAULT_IMG = 'https://res.cloudinary.com/dervs0fx5/image/upload/v1709054146/cl0hmsqdjl1lwnahek0i.png'
BANNED_ROLE = 'ROL0000003'   # TD-004: vừa là "chờ xác nhận email" vừa là "bị khoá"
CONFIRM_SALT = 'email-confirms'
CONFIRM_MAX_AGE = 300        # giây


class LogService:
    """Đăng nhập (Google OAuth, email/mật khẩu), đăng ký và xác nhận email. Không đọc/ghi session."""

    def __init__(self):
        self.account = AccountModel()
        self.user = UserModel()
        self.account_service = AccountService()

    # ---------- Google OAuth ----------

    @staticmethod
    def google_authorization_url(flow):
        """Trả về (URL đăng nhập Google, state cần lưu vào session)."""
        return flow.authorization_url()

    @staticmethod
    def fetch_google_token(flow, authorization_response):
        flow.fetch_token(authorization_response=authorization_response)

    @staticmethod
    def verify_google_identity(flow, client_id):
        """Xác minh id_token Google và trả về thông tin người dùng (sub, name, email...)."""
        credentials = flow.credentials
        cached_session = cachecontrol.CacheControl(requests.session())
        token_request = google.auth.transport.requests.Request(session=cached_session)
        return id_token.verify_oauth2_token(
            id_token=credentials._id_token,
            request=token_request,
            audience=client_id,
            clock_skew_in_seconds=10,
        )

    def user_by_email(self, email):
        return self.user.get_user_by_email(email)

    def is_banned(self, acc_id):
        return self.account.findAccountByAccId(acc_id)._role_id == BANNED_ROLE

    # ---------- Email / mật khẩu ----------

    def check_login(self, email, pwd):
        """TD-001: so mật khẩu plaintext. Trả về (đúng và không bị khoá?, role_id)."""
        return self.account.checkLogin({'email': email, 'password': pwd})

    # ---------- Đăng ký, xác nhận email ----------

    def new_account_ids(self):
        return self.account_service.new_account_ids()

    def register(self, ids, fullname, phone, email, pwd, date, gender):
        """Tạo User + Account (role BANNED_ROLE, chờ xác nhận email).

        Trả về {'exists': True} nếu email đã có, ngược lại {'acc_id', 'result'} với result là thông điệp của model.
        Ngày sinh được parse sau khi kiểm email, nên thiếu ngày sinh với email mới ném lỗi như trước.
        """
        user_id, acc_id = ids
        if self.user.checkEmailIsContain(email):
            return {'exists': True}
        date_formatted = datetime.strptime(date, '%Y-%m-%d').date().strftime('%Y-%m-%d')

        user = User('', user_id, '', fullname, gender, email, date_formatted, phone, DEFAULT_IMG)
        account = Account('', '', pwd, acc_id, BANNED_ROLE)
        return {'acc_id': acc_id, 'result': self.user.createAccount(user, account)}

    @staticmethod
    def confirmation_token(email):
        return URLSafeTimedSerializer(os.getenv("SECRET_KEY")).dumps(email, salt=CONFIRM_SALT)

    @staticmethod
    def mailer(app):
        """Flask-Mail của app; tạo đầu request đăng ký (như code cũ) để config mail sai thì không ghi DB."""
        return Mail(app)

    @staticmethod
    def send_confirmation_mail(mail, email, confirm_url):
        msg = Message('Confirm Email', sender='tiendat79197@gmail.com', recipients=[email])
        msg.body = (f'Get link below to confirm your email, you only have 5 minutes to do thist action:\n'
                    f'{confirm_url}\n')
        mail.send(msg)

    def account_to_confirm(self, token, acc_id):
        """Kiểm token (ném SignatureExpired nếu quá hạn) và trả về tài khoản đang chờ xác nhận, hoặc None."""
        URLSafeTimedSerializer(os.getenv("SECRET_KEY")).loads(token, salt=CONFIRM_SALT, max_age=CONFIRM_MAX_AGE)
        return self.account.findAccountByAccId(acc_id)

    def activate_account(self, acc_id):
        self.account.updateRoleById(acc_id, 'ROL0000002')
