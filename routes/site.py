from flask import Blueprint, session, redirect
from app.middlewares.SiteMiddleWare import SiteMiddleWare

site = Blueprint('site', __name__)

def login_is_required(function):
    def wrapper(*args, **kwargs):
        if "google_id" not in session:
            # return abort(401)  # Authorization required
            return redirect("/home")
        else:
            return function()

    return wrapper

# [GET]
@site.route('/home', methods=['get'])
def index():
    return SiteMiddleWare().home()

# [GET]
@site.route('/', methods=['get'])
@login_is_required
def home():
    return SiteMiddleWare().index();

@site.route('/home/medical_record', methods=['post'])
def home_medical_record():
    return SiteMiddleWare().home_medical_record()