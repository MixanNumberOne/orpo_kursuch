from flask import Blueprint, jsonify

from texture_catalog import texture_catalog

textures = Blueprint("textures", __name__)


@textures.get("/api/textures")
def texture_folders():
    return jsonify(texture_catalog())
