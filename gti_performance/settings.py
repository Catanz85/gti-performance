import os


class BaseConfig:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DEBUG = False
    TESTING = False


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class TestingConfig(BaseConfig):
    TESTING = True


CONFIGURATIONS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
}


def load_configuration(app, config_name):
    if config_name not in CONFIGURATIONS:
        raise ValueError(
            f"Unknown configuration: {config_name}"
        )

    app.config.from_object(CONFIGURATIONS[config_name])

    required_variables = {
        "SECRET_KEY": "SECRET_KEY",
        "SQLALCHEMY_DATABASE_URI": (
            "DEV_DATABASE_URI"
            if config_name == "development"
            else "TEST_DATABASE_URI"
        ),
    }

    for config_key, env_name in required_variables.items():
        value = os.getenv(env_name)

        if not value or not value.strip():
            raise RuntimeError(
                f"Missing environment variable: {env_name}"
            )

        if config_key == "SECRET_KEY" and value == "replace-with-local-secret":
            raise RuntimeError(
                "Replace the example secret with a local secret."
            )

        app.config[config_key] = value

    app.config["APP_CONFIG"] = config_name
