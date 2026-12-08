import os

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


def require_environment_variable(name):
    value = os.getenv(name)

    if not value or not value.strip():
        raise RuntimeError(
            f"Missing environment variable: {name}"
        )

    if value in (
        "replace-with-local-secret",
        "replace_with_a_real_secret",
    ):
        raise RuntimeError(
            f"Replace the example value for {name}."
        )

    return value


class BaseConfig:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DEBUG = False
    TESTING = False

    def __init__(self):
        self.SECRET_KEY = require_environment_variable(
            "SECRET_KEY"
        )

        self.JWT_SECRET = require_environment_variable(
            "JWT_SECRET"
        )

        self.SQLALCHEMY_DATABASE_URI = (
            self.resolve_database_uri()
        )

        try:
            make_url(self.SQLALCHEMY_DATABASE_URI)
        except ArgumentError:
            raise ValueError(
                "Invalid database URL."
            ) from None

    def resolve_database_uri(self):
        return require_environment_variable(
            "DATABASE_URL"
        )


class DevelopmentConfig(BaseConfig):
    DEBUG = True

    def resolve_database_uri(self):
        return (
            os.getenv("DATABASE_URL")
            or "sqlite:///dev.db"
        )


class TestingConfig(BaseConfig):
    TESTING = True

    def resolve_database_uri(self):
        # An explicit testing URI preserves database isolation.
        testing_uri = os.getenv("TEST_DATABASE_URI")

        if testing_uri:
            return testing_uri

        return require_environment_variable(
            "DATABASE_URL"
        )


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False


CONFIGURATIONS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def load_configuration(app, config_name):
    if config_name not in CONFIGURATIONS:
        raise ValueError(
            f"Unknown configuration: {config_name}"
        )

    configuration = CONFIGURATIONS[config_name]()

    app.config.from_object(configuration)

    app.config["APP_CONFIG"] = config_name

    app.config["CONFIG_CLASS"] = (
        type(configuration).__name__
    )
