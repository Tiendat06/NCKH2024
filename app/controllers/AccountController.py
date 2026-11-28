from flask import render_template, redirect, session
from app.services.AccountService import AccountService


class AccountController:
    def __init__(self):
        self.service = AccountService()

    # [GET] /account
    def index(self, pages):
        pages = int(pages)
        data = self.service.list_accounts(pages)
        if self.service.is_regular_user(session.get("acc_id")):
            return redirect("/")
        return render_template("index.html", content='index', page='account', zip_data=data['zip_data'],
                               total_pages=data['total_pages'], pages=pages)

    # [GET] /account/changeRole/<role_name>/<acc_id>
    def updateRole(self, role_name, acc_id):
        self.service.update_role(role_name, acc_id)
        return redirect("/") if self.service.is_regular_user(session.get("acc_id")) else redirect("/account")

    # [GET] /account/resetPassword/<acc_id>
    def resetPassword(self, acc_id):
        self.service.reset_password(acc_id)
        return redirect("/") if self.service.is_regular_user(session.get("acc_id")) else redirect("/account")
