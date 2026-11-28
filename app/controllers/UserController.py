from flask import request, render_template, redirect, jsonify, session
from app.services.UserService import UserService


class UserController:
    def __init__(self):
        self.service = UserService()

    # [GET] /user/get_user_info
    def get_user_info(self):
        return jsonify(self.service.user_info('user_name' in session and 'user_img' in session,
                                              session.get('user_name'), session.get('user_img'),
                                              session.get('acc_id'), session.get('user_id')))

    # [GET] /user
    def index(self, pages):
        pages = int(pages)
        data = self.service.list_users(pages)
        if self.service.account_service.is_regular_user(session.get("acc_id")):
            return redirect("/")
        return render_template("index.html", content='index', page='user', zip_data=data['zip_data'],
                               total_pages=data['total_pages'], pages=pages)

    # [POST, AJAX]  /user/add
    def add_user(self):
        self.service.require_account(session.get("acc_id"))
        ids = self.service.new_account_ids()
        return jsonify(self.service.add_user(ids, request.get_json()))

    # [POST, AJAX]  /user/edit
    def edit_user(self):
        self.service.require_account(session.get("acc_id"))
        return jsonify(self.service.edit_user(request.get_json()))

    # [POST, AJAX]  /user/delete
    def delete_user(self):
        self.service.require_account(session.get("acc_id"))
        return jsonify(self.service.delete_user(request.get_json().get('id')))

    # [GET] /user/profile
    def user_profile(self):
        if 'account' not in session:
            return redirect('/')
        user_email = session.get('account')
        user = self.service.profile(user_email)
        return render_template("index.html", content='index', page='user_profile', user_email=user_email, user=user)

    # [POST, AJAX] /user/profile/edit_personal_information
    def edit_personal_information(self):
        img_file = request.files['img'] if 'img' in request.files else None
        message, saved, img_url = self.service.edit_personal_information(request.form, img_file,
                                                                         session.get('user_img'))
        if saved:
            session['user_img'] = img_url
        return jsonify(message)

    # [POST, AJAX] /user/profile/change_pwd
    def change_pwd(self):
        return jsonify(self.service.change_password(session.get('acc_id'), request.form))
