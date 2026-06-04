from app import models  # noqa: F401
from app.config import Config
from app.errors import register_error_handlers
from app.extensions import db, migrate
from app.openapi import register_openapi
from app.routes import register_blueprints


def register_extensions(app):
    db.init_app(app)
    migrate.init_app(app, db)


def create_app(config_object=Config):
    from flask import Flask

    app = Flask(__name__)
    app.config.from_object(config_object)

    register_extensions(app)
    register_blueprints(app)
    register_openapi(app)
    register_error_handlers(app)

    return app
