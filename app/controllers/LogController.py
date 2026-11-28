from flask import abort, render_template, request, session, redirect, make_response, url_for
from itsdangerous import SignatureExpired

from app.services.LogService import LogService


class LogController:
    def __init__(self):
        self.service = LogService()

    # [GET] /log/login_gmail
    def loginByGoogle(self, flow):
        authorization_url, state = self.service.google_authorization_url(flow)
        session["state"] = state
        return redirect(authorization_url)

    # [GET] /log/login
    def login(self):
        if 'account' in session:
            return redirect('/')
        return render_template('/log/login.html')

    # [GET] /log/callback
    def callback(self, flow, GOOGLE_CLIENT_ID):
        self.service.fetch_google_token(flow, request.url)
        if not session["state"] == request.args["state"]:
            abort(500)  # State does not match!

        id_info = self.service.verify_google_identity(flow, GOOGLE_CLIENT_ID)
        session["google_id"] = id_info.get("sub")
        session["name"] = id_info.get("name")
        user = self.service.user_by_email(id_info.get("email"))
        if user is None:
            return render_template("/log/login.html", error='Your email has not been created')

        session["account"] = id_info.get("email")
        session['user_name'] = user._name
        session['user_img'] = user._img_profile
        session['user_id'] = user._user_id
        session['acc_id'] = user._acc_id
        if self.service.is_banned(user._acc_id):
            session.pop('account')
            return render_template("/log/login.html", error='Your account has been banned!')
        return redirect("/")

    def protected_area(self):
        print(session.get("account"))
        return "Hi world"

    # [POST] /log/login
    def loginPost(self):
        email = request.form.get("email")
        ok, _ = self.service.check_login(email, request.form.get("pwd"))
        if not ok:
            # checkLogin trả False cho cả sai mật khẩu lẫn bị khoá, nên mọi lần sai đều báo "banned" (nhánh
            # "Invalid email or password" của code cũ không bao giờ chạy tới). Email không tồn tại thì checkLogin
            # ném TypeError trước khi tới đây (trang lỗi). Giữ nguyên hành vi.
            return render_template("/log/login.html", error='Your account has been banned!')

        session['account'] = email
        user = self.service.user_by_email(email)
        session['google_id'] = "Test"
        response = make_response(redirect('/'))
        response.set_cookie('user_name', user._name)
        response.set_cookie('user_img', user._img_profile)
        session['user_name'] = user._name
        session['user_img'] = user._img_profile
        session['user_id'] = user._user_id
        session['acc_id'] = user._acc_id
        return response

    # [GET] /log/logout
    def logout(self):
        google_id = session.get("google_id")
        session.clear()
        session['google_id'] = google_id
        return redirect('/')

    # [GET] /log/register
    def register(self):
        return render_template('/log/login.html', register="register")

    # [POST] /log/register
    def registerPost(self, app):
        mail = self.service.mailer(app)
        ids = self.service.new_account_ids()
        form = request.form
        email = form.get('email')
        created = self.service.register(ids, form.get('fullname'), form.get('phone'), email, form.get('pwd'),
                                        form.get('date'), form.get('gender'))
        if created.get('exists'):
            return render_template('/log/login.html', register="register", result='Your email has been contained !')

        session['acc_id'] = created['acc_id']
        token = self.service.confirmation_token(email)
        confirm_url = url_for('log.confirm_email', token=token, _external=True)
        self.service.send_confirmation_mail(mail, email, confirm_url)
        return render_template('/log/login.html', register="register", result=created['result'])

    # [GET] /log/confirm_email/<token>
    def confirm_email(self, token):
        if 'account' not in session:
            return redirect("/")
        try:
            acc_id = session.get('acc_id')
            if not self.service.account_to_confirm(token, acc_id):
                return redirect("/")
            session.pop('acc_id')
            self.service.activate_account(acc_id)
            return render_template("/log/verified.html")
        except SignatureExpired:
            return render_template("/log/failed.html")
