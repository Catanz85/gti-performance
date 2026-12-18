import os

from flask import Flask
from dotenv import load_dotenv

from .settings import load_configuration
from .extensions import db, migrate



def _register_error_handlers(app):
    """Normalize framework errors without discarding HTTP headers."""
    error_contract = {
        400: ("invalid_input", "Invalid request."),
        401: ("invalid_token", "Authentication required."),
        403: ("forbidden", "Access forbidden."),
        404: ("not_found", "Requested resource not found."),
        405: ("method_not_allowed", "Method not allowed."),
        500: (
            "internal_server_error",
            "An internal server error occurred.",
        ),
    }

    def handle_http_error(error):
        status = error.code
        code, message = error_contract[status]

        if status == 500:
            original = getattr(error, "original_exception", None)

            if original is not None:
                app.logger.error(
                    "Unhandled application exception.",
                    exc_info=(
                        type(original),
                        original,
                        original.__traceback__,
                    ),
                )
            else:
                app.logger.error(
                    "Internal server error: %s",
                    error,
                )

        response = error.get_response()

        response.set_data(
            app.json.dumps({
                "code": code,
                "message": message,
            }) + "\n"
        )

        response.content_type = "application/json"

        return response

    for status in error_contract:
        app.register_error_handler(status, handle_http_error)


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

    # JWT issuance configuration.
    # Secrets are supplied externally and are never stored in source.
    app.config.setdefault(
        "JWT_SECRET_KEY",
        os.environ.get("JWT_SECRET_KEY"),
    )

    app.config.setdefault(
        "JWT_ACCESS_TOKEN_EXPIRES_SECONDS",
        os.environ.get(
            "JWT_ACCESS_TOKEN_EXPIRES_SECONDS",
            "3600",
        ),
    )

    _register_error_handlers(app)

    return app
