from flask import Blueprint
from app.middlewares.UserMiddleWare import UserMiddleWare

user = Blueprint('user', __name__)

# [GET]
@user.route('/user', methods=['get'])
def index_none_pagination():
    return UserMiddleWare().index(1)

# [GET]
@user.route('/user/<pages>', methods=['get'])
def index(pages):
    return UserMiddleWare().index(pages)

# [POST, AJAX]
@user.route('/user/add', methods=['post'])
def add_user():
    return UserMiddleWare().add_user()

# [POST, AJAX]
@user.route('/user/edit', methods=['post'])
def edit_user():
    return UserMiddleWare().edit_user()

# [POST, AJAX]
@user.route('/user/delete', methods=['post'])
def delete_user():
    return UserMiddleWare().delete_user()

@user.route('/user/profile', methods=['get'])
def user_profile():
    return UserMiddleWare().user_profile()

@user.route('/user/profile/edit_personal_information', methods=['post'])
def edit_personal_information():
    return UserMiddleWare().edit_personal_information()

@user.route('/user/get_user_info', methods=['get'])
def get_user_info():
    return UserMiddleWare().get_user_info()

@user.route('/user/profile/change_pwd', methods=['post'])
def change_pwd():
    return UserMiddleWare().change_pwd()