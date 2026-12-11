import os

from flask import Flask
from dotenv import load_dotenv

from .settings import load_configuration
from .extensions import db, migrate


def create_app(config_name=None):
    load_dotenv()

    selected_config = (
        config_name or os.getenv("APP_CONFIG", "development")
    )

    app = Flask(__name__)

    # Load configuration before initializing extensions.
    load_configuration(app, selected_config)

    os.makedirs(app.instance_path, exist_ok=True)

    try:
        db.init_app(app)
    except Exception as exc:
        raise RuntimeError(
            "Database extension initialization failed."
        ) from exc

    # Import the model so migration metadata recognizes it.
    from .builds import PerformanceBuild
    from .users import User

    migrate.init_app(app, db)

    # Register the application blueprint.
    from .performance import performance

    app.register_blueprint(performance)

    from .auth import auth
    app.register_blueprint(auth)

    return app
