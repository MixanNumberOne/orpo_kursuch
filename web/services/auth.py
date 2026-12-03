import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from db import db, now
from errors import ApiError
from repositories import users
from validation import clean_email, clean_password, clean_username


def user_view(row):
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"] or "",
        "created_at": row["created_at"],
        "is_admin": bool(row["is_admin"]),
    }


def current(uid):
    if not uid:
        return None
    with db() as conn:
        row = users.find(conn, uid)
    if row is None:
        return None
    return user_view(row)


def register(username, password):
    username = clean_username(username)
    password = clean_password(password)
    stamp = now()
    try:
        with db() as conn:
            uid = users.create(conn, username, generate_password_hash(password), stamp)
            row = users.find(conn, uid)
    except sqlite3.IntegrityError:
        raise ApiError("Такое имя уже занято", 409) from None
    return user_view(row)


def login(username, password):
    if not isinstance(username, str) or not isinstance(password, str):
        raise ApiError("Неверное имя или пароль", 401)
    with db() as conn:
        row = users.find_by_name(conn, username.strip())
    if row is None or not check_password_hash(row["password_hash"], password):
        raise ApiError("Неверное имя или пароль", 401)
    return user_view(row)


def change_username(uid, username):
    username = clean_username(username)
    try:
        with db() as conn:
            row = users.find(conn, uid)
            if row is None:
                raise ApiError("Требуется авторизация", 401)
            if row["username"] != username:
                users.update_username(conn, uid, username)
                row = users.find(conn, uid)
    except sqlite3.IntegrityError:
        raise ApiError("Такое имя уже занято", 409) from None
    return user_view(row)


def change_email(uid, email):
    email = clean_email(email)
    with db() as conn:
        users.update_email(conn, uid, email)
        row = users.find(conn, uid)
    if row is None:
        raise ApiError("Требуется авторизация", 401)
    return user_view(row)


def change_password(uid, current_password, new_password):
    new_password = clean_password(new_password)
    if not isinstance(current_password, str) or not current_password:
        raise ApiError("Введите текущий пароль")
    with db() as conn:
        row = users.password_row(conn, uid)
        if row is None or not check_password_hash(row["password_hash"], current_password):
            raise ApiError("Неверный пароль", 401)
        users.update_password(conn, uid, generate_password_hash(new_password))
