from flask import Blueprint, g, jsonify

from app.auth.decorators import token_required
from app.models import User
from extensions import db


main_bp = Blueprint("main", __name__)


@main_bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@main_bp.get("/admin/ping")
@token_required
def admin_ping():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return jsonify({
            "code": "UNAUTHORIZED",
            "message": "Account no longer exists.",
        }), 401

    if user.role != "admin":
        return jsonify({
            "code": "FORBIDDEN",
            "message": "Admin access required.",
        }), 403

    return jsonify({"status": "ok", "message": "Admin access confirmed."}), 200
