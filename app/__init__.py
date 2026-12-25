from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from config import DevelopmentConfig, TestingConfig, ProductionConfig
from extensions import db, migrate


def create_app(config_name):
    config_classes = {
        "dev": DevelopmentConfig,
        "test": TestingConfig,
        "prod": ProductionConfig,
    }
    if config_name not in config_classes:
        raise ValueError(f"Unknown configuration: {config_name}")

    app = Flask(__name__)
    app.config.from_object(config_classes[config_name])
    app.config["CONFIG_NAME"] = config_name

    jwt_secret = app.config.get("JWT_SECRET")
    if not jwt_secret or not jwt_secret.strip():
        raise RuntimeError("JWT_SECRET is required and must not be blank")

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError(f"DATABASE_URL is required for {config_name} configuration")

    db.init_app(app)

    from app import models

    migrate.init_app(app, db)

    from app.main import main_bp

    from app.auth import auth_bp

    from app.runs import runs_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(runs_bp)

    def json_framework_error(error, code, message):
        response = error.get_response()
        response.set_data(app.json.dumps({"code": code, "message": message}))
        response.content_type = "application/json"
        return response

    def handle_400(error):
        return json_framework_error(error, "BAD_REQUEST", "Bad request.")

    def handle_401(error):
        return json_framework_error(error, "UNAUTHORIZED", "Authentication required.")

    def handle_403(error):
        return json_framework_error(error, "FORBIDDEN", "Access forbidden.")

    def handle_404(error):
        return json_framework_error(error, "NOT_FOUND", "Resource not found.")

    def handle_405(error):
        return json_framework_error(error, "METHOD_NOT_ALLOWED", "Method not allowed.")

    def handle_500(error):
        db.session.rollback()
        return json_framework_error(error, "INTERNAL_SERVER_ERROR", "An unexpected error occurred.")

    app.register_error_handler(400, handle_400)
    app.register_error_handler(401, handle_401)
    app.register_error_handler(403, handle_403)
    app.register_error_handler(404, handle_404)
    app.register_error_handler(405, handle_405)
    app.register_error_handler(500, handle_500)
    return app
