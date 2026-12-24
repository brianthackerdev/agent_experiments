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
    return app
