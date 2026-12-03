from flask import Blueprint, jsonify, session

from security import auth_required, require_csrf
from services import auth as auth_service
from validation import body

auth = Blueprint("auth", __name__)


@auth.get("/api/auth/me")
def me():
    uid = session.get("user_id")
    user = auth_service.current(uid)
    if uid and user is None:
        session.pop("user_id", None)
    return jsonify(user=user)


@auth.post("/api/auth/register")
def register():
    require_csrf()
    data = body()
    user = auth_service.register(data.get("username"), data.get("password"))
    session["user_id"] = user["id"]
    session.permanent = True
    return jsonify(user=user), 201


@auth.post("/api/auth/login")
def login():
    require_csrf()
    data = body()
    user = auth_service.login(data.get("username"), data.get("password"))
    session["user_id"] = user["id"]
    session.permanent = True
    return jsonify(user=user)


@auth.post("/api/auth/logout")
def logout():
    require_csrf()
    session.pop("user_id", None)
    return jsonify(ok=True)


@auth.get("/api/account")
@auth_required
def account():
    return jsonify(user=auth_service.current(session["user_id"]))


@auth.put("/api/account/username")
@auth_required
def account_username():
    user = auth_service.change_username(session["user_id"], body().get("username"))
    return jsonify(user=user)


@auth.put("/api/account/email")
@auth_required
def account_email():
    user = auth_service.change_email(session["user_id"], body().get("email"))
    return jsonify(user=user)


@auth.put("/api/account/password")
@auth_required
def account_password():
    data = body()
    auth_service.change_password(session["user_id"], data.get("current_password"), data.get("password"))
    return jsonify(ok=True)
