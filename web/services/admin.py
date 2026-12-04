from db import db, now
from errors import ApiError
from repositories import admin as repo
from repositories import social


def overview():
    with db() as conn:
        users = repo.list_users(conn)
        maps = repo.list_maps(conn)
        comments = repo.list_comments(conn)
    return {
        "users": [
            {
                "id": row["id"],
                "username": row["username"],
                "email": row["email"] or "",
                "created_at": row["created_at"],
                "is_admin": bool(row["is_admin"]),
            }
            for row in users
        ],
        "maps": [
            {
                "id": row["id"],
                "name": row["name"],
                "owner": row["owner"],
                "is_public": bool(row["is_public"]),
                "updated_at": row["updated_at"],
            }
            for row in maps
        ],
        "comments": [dict(row) for row in comments],
    }


def hide_map(map_id):
    with db() as conn:
        if repo.hide_map(conn, map_id, now()) == 0:
            raise ApiError("Карта не найдена", 404)


def delete_tag(tag_id):
    with db() as conn:
        if repo.delete_tag(conn, tag_id) == 0:
            raise ApiError("Тег не найден", 404)


def delete_comment(comment_id):
    with db() as conn:
        row = social.comment_author(conn, comment_id)
        if row is None:
            raise ApiError("Комментарий не найден", 404)
        social.delete_comment(conn, comment_id)


def delete_user(actor_id, user_id):
    if actor_id == user_id:
        raise ApiError("Нельзя удалить свою учётную запись")
    with db() as conn:
        row = conn.execute("SELECT is_admin FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise ApiError("Пользователь не найден", 404)
        if row["is_admin"]:
            others = conn.execute(
                "SELECT COUNT(*) AS n FROM users WHERE is_admin = 1 AND id != ?",
                (user_id,),
            ).fetchone()["n"]
            if others == 0:
                raise ApiError("Нельзя удалить единственного администратора")
        repo.delete_user(conn, user_id)
