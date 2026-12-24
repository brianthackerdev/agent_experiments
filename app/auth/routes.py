import re
from datetime import datetime, timedelta, timezone

import jwt

from flask import current_app, g, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.auth import auth_bp
from app.auth.decorators import token_required
from app.models import User
from extensions import db


EMAIL_PATTERN = re.compile(
    r"[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*@"
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
    r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
)


def validation_error(errors):
    return jsonify({
        "code": "VALIDATION_ERROR",
        "message": "Invalid input.",
        "errors": errors,
    }), 400


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return validation_error({"body": ["A JSON object is required."]})

    errors = {}
    unknown = sorted(set(data) - {"email", "password"})
    if unknown:
        errors["body"] = [f"Unknown fields: {', '.join(unknown)}."]

    email = data.get("email")
    if not isinstance(email, str) or not email.strip():
        errors["email"] = ["A non-empty email string is required."]
    else:
        email = email.strip().lower()
        if len(email) > 254:
            errors["email"] = ["Must contain at most 254 characters."]
        elif len(email.split("@", 1)[0]) > 64 or not EMAIL_PATTERN.fullmatch(email):
            errors["email"] = ["Enter a valid email address."]

    password = data.get("password")
    if not isinstance(password, str) or not password:
        errors["password"] = ["A non-empty password string is required."]
    elif len(password) < 15:
        errors["password"] = ["Must contain at least 15 characters."]
    elif len(password) > 128:
        errors["password"] = ["Must contain at most 128 characters."]

    if errors:
        return validation_error(errors)

    user = User(email=email, password_hash=generate_password_hash(password))
    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        existing = db.session.execute(
            db.select(User).filter_by(email=email)
        ).scalar_one_or_none()
        if existing is None:
            raise
        return jsonify({
            "code": "EMAIL_EXISTS",
            "message": "An account with this email already exists.",
            "errors": {"email": ["This email is already registered."]},
        }), 409

    created_at = user.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    }), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return validation_error({"body": ["A JSON object is required."]})

    errors = {}
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not email.strip():
        errors["email"] = ["A non-empty email string is required."]
    if not isinstance(password, str) or not password:
        errors["password"] = ["A non-empty password string is required."]
    if errors:
        return validation_error(errors)

    user = db.session.execute(
        db.select(User).filter_by(email=email.strip().lower())
    ).scalar_one_or_none()
    if user is None or not check_password_hash(user.password_hash, password):
        return jsonify({
            "code": "LOGIN_FAILED",
            "message": "Invalid email or password.",
        }), 401

    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=current_app.config["JWT_LIFETIME_SECONDS"]
    )
    payload = {"sub": str(user.id), "role": user.role, "exp": expires_at}
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET"],
        algorithm=current_app.config["JWT_ALGORITHM"],
    )
    return jsonify({"access_token": token}), 200


@auth_bp.route("/me", methods=["GET"])
@token_required
def me():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Account not found.",
        }), 404

    created_at = user.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return jsonify({
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "created_at": created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    }), 200


@auth_bp.route("/me", methods=["PATCH"])
@token_required
def update_me():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Account not found.",
        }), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return validation_error({"body": ["A JSON object is required."]})

    unknown = sorted(set(data) - {"email"})
    if unknown:
        return validation_error({
            "body": [f"Unknown fields: {', '.join(unknown)}."]
        })

    email = data.get("email")
    if not isinstance(email, str) or not email.strip():
        return validation_error({
            "email": ["A non-empty email string is required."]
        })
    email = email.strip().lower()
    if len(email) > 254:
        return validation_error({
            "email": ["Must contain at most 254 characters."]
        })
    if len(email.split("@", 1)[0]) > 64 or not EMAIL_PATTERN.fullmatch(email):
        return validation_error({"email": ["Enter a valid email address."]})

    user_id = user.id
    user.email = email
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        existing = db.session.execute(
            db.select(User).where(User.email == email, User.id != user_id)
        ).scalar_one_or_none()
        if existing is None:
            raise
        return jsonify({
            "code": "EMAIL_EXISTS",
            "message": "An account with this email already exists.",
            "errors": {"email": ["This email is already registered."]},
        }), 409

    return me()
