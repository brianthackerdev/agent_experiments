from functools import wraps

import jwt
from flask import current_app, g, jsonify, request


def token_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        parts = header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "A valid Bearer token is required.",
            }), 401

        try:
            claims = jwt.decode(
                parts[1],
                current_app.config["JWT_SECRET"],
                algorithms=[current_app.config["JWT_ALGORITHM"]],
                options={"require": ["sub", "exp"]},
            )
            sub = claims["sub"]
            if not isinstance(sub, str) or not sub.isascii() or not sub.isdecimal():
                raise ValueError("Invalid subject")
            user_id = int(sub)
            if user_id <= 0:
                raise ValueError("Invalid subject")
        except jwt.ExpiredSignatureError:
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "Token has expired.",
            }), 401
        except (jwt.InvalidTokenError, ValueError, TypeError):
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "Invalid token.",
            }), 401

        g.current_user_id = user_id
        return view(*args, **kwargs)

    return wrapped
