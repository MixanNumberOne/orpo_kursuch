import json

from db import db, now
from errors import ApiError
from repositories import social
from validation import clean_comment, sanitize_public


def list_gallery(oldest):
    with db() as conn:
        rows = social.list_gallery(conn, oldest)
        scores = social.vote_scores(conn, [row["id"] for row in rows])
    items = []
    for row in rows:
        item = dict(row)
        item["score"] = scores.get(row["id"], 0)
        items.append(item)
    return items


def gallery_map(map_id, uid):
    with db() as conn:
        row = social.public_map(conn, map_id)
        if row is None:
            raise ApiError("Карта не найдена", 404)
        comments = social.comments_for(conn, map_id, uid)
        score = social.vote_score(conn, map_id)
        mine = social.user_vote(conn, map_id, uid)
    return {
        "id": row["id"],
        "name": row["name"],
        "author": row["author"],
        "updated_at": row["updated_at"],
        "data": sanitize_public(json.loads(row["data_json"])),
        "comments": comments,
        "score": score,
        "my_vote": mine,
    }


def add_comment(map_id, uid, text):
    text = clean_comment(text)
    stamp = now()
    with db() as conn:
        row = social.map_visibility(conn, map_id)
        if row is None or not row["is_public"]:
            raise ApiError("Комментировать можно только публичные карты", 404)
        comment_id, author = social.add_comment(conn, map_id, uid, text, stamp)
    return {"id": comment_id, "text": text, "created_at": stamp, "author": author, "mine": True}


def delete_comment(comment_id, uid):
    with db() as conn:
        row = social.comment_author(conn, comment_id)
        if row is None or row["author_id"] != uid:
            raise ApiError("Комментарий не найден", 404)
        social.delete_comment(conn, comment_id)


def set_vote(map_id, uid, value):
    if value is True or value is False or value not in (1, -1, 0):
        raise ApiError("Оценка должна быть лайком или дизлайком")
    with db() as conn:
        row = social.map_visibility(conn, map_id)
        if row is None or not row["is_public"]:
            raise ApiError("Оценивать можно только публичные карты", 404)
        if value == 0:
            social.clear_vote(conn, map_id, uid)
        else:
            social.set_vote(conn, map_id, uid, value)
        return {"score": social.vote_score(conn, map_id), "my_vote": social.user_vote(conn, map_id, uid)}


def shared_map(token):
    with db() as conn:
        row = social.shared_map(conn, token)
    if row is None or not row["is_public"]:
        raise ApiError("Доступ к карте закрыт", 403)
    return {
        "name": row["name"],
        "author": row["author"],
        "updated_at": row["updated_at"],
        "data": sanitize_public(json.loads(row["data_json"])),
    }


def notifications(uid):
    with db() as conn:
        rows = social.notifications(conn, uid)
    return [dict(row) for row in rows]
