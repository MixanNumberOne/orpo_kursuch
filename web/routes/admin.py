from flask import Blueprint, jsonify, session

from security import admin_required
from services import admin as admin_service

admin = Blueprint("admin", __name__)


@admin.get("/api/admin")
@admin_required
def overview():
    return jsonify(admin_service.overview())


@admin.post("/api/admin/maps/<int:map_id>/hide")
@admin_required
def hide_map(map_id):
    admin_service.hide_map(map_id)
    return jsonify(ok=True)


@admin.delete("/api/admin/tags/<int:tag_id>")
@admin_required
def delete_tag(tag_id):
    admin_service.delete_tag(tag_id)
    return jsonify(ok=True)


@admin.delete("/api/admin/comments/<int:comment_id>")
@admin_required
def delete_comment(comment_id):
    admin_service.delete_comment(comment_id)
    return jsonify(ok=True)


@admin.delete("/api/admin/users/<int:user_id>")
@admin_required
def delete_user(user_id):
    admin_service.delete_user(session["user_id"], user_id)
    return jsonify(ok=True)
