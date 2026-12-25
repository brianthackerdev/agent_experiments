from flask import jsonify


def validation_error(errors):
    return jsonify({
        "code": "VALIDATION_ERROR",
        "message": "Invalid input.",
        "errors": errors,
    }), 400
