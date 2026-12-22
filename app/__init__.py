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

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError(f"DATABASE_URL is required for {config_name} configuration")

    db.init_app(app)
    migrate.init_app(app, db)

    from app.main import main_bp

    app.register_blueprint(main_bp)
    return app
