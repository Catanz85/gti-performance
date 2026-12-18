import re
import sqlite3
from datetime import timezone

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import generate_password_hash

from .extensions import db
from .users import User


auth = Blueprint("auth", __name__)

EMAIL_MAX_LENGTH = 254
PASSWORD_MAX_LENGTH = 128

EMAIL_PATTERN = re.compile(
    r"[^@\s.]+(?:\.[^@\s.]+)*@"
    r"[^@\s.]+(?:\.[^@\s.]+)+"
)


def registration_error(code, message, status):
    return jsonify({
        "code": code,
        "message": message,
    }), status


def invalid_input(message):
    return registration_error(
        "invalid_input",
        message,
        400,
    )


def duplicate_email():
    return registration_error(
        "duplicate_email",
        "An account with this email already exists.",
        409,
    )


@auth.post("/users")
def register_user():
    """Validate and create a user without exposing credentials."""

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return invalid_input(
            "Request body must be a JSON object."
        )

    if set(data) != {"email", "password"}:
        return invalid_input(
            "Request must contain exactly email and password."
        )

    email = data["email"]
    password = data["password"]

    if not isinstance(email, str):
        return invalid_input(
            "Email must be a string."
        )

    if not isinstance(password, str):
        return invalid_input(
            "Password must be a string."
        )

    email = email.strip().lower()

    if (
        not email
        or len(email) > EMAIL_MAX_LENGTH
        or EMAIL_PATTERN.fullmatch(email) is None
    ):
        return invalid_input(
            "Email must be a valid address of at most 254 characters."
        )

    if not password or len(password) > PASSWORD_MAX_LENGTH:
        return invalid_input(
            "Password must contain between 1 and 128 characters."
        )

    try:
        existing = db.session.scalar(
            select(User).where(User.email == email)
        )

        if existing is not None:
            return duplicate_email()

        user = User(
            email=email,
            password_hash=generate_password_hash(password),
        )

        db.session.add(user)
        db.session.flush()

        created_at = user.created_at

        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        else:
            created_at = created_at.astimezone(timezone.utc)

        public_user = {
            "id": user.id,
            "email": user.email,
            "created_at": created_at.isoformat().replace(
                "+00:00", "Z"
            ),
        }

        db.session.commit()

    except IntegrityError as exc:
        db.session.rollback()

        original = exc.orig

        if (
            isinstance(original, sqlite3.IntegrityError)
            and getattr(original, "sqlite_errorcode", None)
            == sqlite3.SQLITE_CONSTRAINT_UNIQUE
            and str(original)
            == "UNIQUE constraint failed: users.email"
        ):
            return duplicate_email()

        current_app.logger.error(
            "Registration failed because of a database constraint."
        )

        return registration_error(
            "registration_failed",
            "Unable to create account.",
            500,
        )

    except SQLAlchemyError:
        db.session.rollback()

        current_app.logger.error(
            "Registration database operation failed."
        )

        return registration_error(
            "registration_failed",
            "Unable to create account.",
            500,
        )

    return jsonify(public_user), 201


@auth.post("/users/login")
def login_user():
    """Verify credentials and issue a short-lived access token."""
    from datetime import datetime, timedelta, timezone

    import jwt
    from flask import current_app, jsonify, request
    from sqlalchemy import select
    from werkzeug.security import check_password_hash

    from .extensions import db
    from .users import User

    def invalid_input():
        return jsonify(
            code="invalid_input",
            message="A valid email and password are required.",
        ), 400

    def invalid_credentials():
        return jsonify(
            code="invalid_credentials",
            message="Invalid email or password.",
        ), 401

    if not request.is_json:
        return invalid_input()

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return invalid_input()

    if set(payload) != {"email", "password"}:
        return invalid_input()

    email = payload["email"]
    password = payload["password"]

    if not isinstance(email, str):
        return invalid_input()

    if not isinstance(password, str):
        return invalid_input()

    email = email.strip().lower()

    if not email or len(email) > 254:
        return invalid_input()

    if not password or len(password) > 128:
        return invalid_input()

    user = db.session.execute(
        select(User).where(User.email == email)
    ).scalar_one_or_none()

    if user is None:
        return invalid_credentials()

    if not check_password_hash(user.password_hash, password):
        return invalid_credentials()

    # Signing configuration is read only after credentials verify.
    signing_secret = current_app.config.get("JWT_SECRET_KEY")
    configured_lifetime = current_app.config.get(
        "JWT_ACCESS_TOKEN_EXPIRES_SECONDS"
    )

    if (
        not isinstance(signing_secret, str)
        or len(signing_secret.encode("utf-8")) < 32
    ):
        return jsonify(
            code="authentication_unavailable",
            message="Authentication is temporarily unavailable.",
        ), 503

    try:
        lifetime_seconds = int(configured_lifetime)

        if isinstance(configured_lifetime, bool):
            raise ValueError

        if lifetime_seconds <= 0:
            raise ValueError

        expiration = datetime.now(timezone.utc) + timedelta(
            seconds=lifetime_seconds
        )
    except (TypeError, ValueError, OverflowError):
        return jsonify(
            code="authentication_unavailable",
            message="Authentication is temporarily unavailable.",
        ), 503

    claims = {
        "sub": str(user.id),
        "exp": expiration,
    }

    access_token = jwt.encode(
        claims,
        signing_secret,
        algorithm="HS256",
    )

    return jsonify(access_token=access_token), 200


def require_auth(view):
    """Require a valid JWT identifying an existing user."""
    import re
    from functools import wraps

    import jwt
    from flask import current_app, g, jsonify, request

    from .extensions import db
    from .users import User

    def unauthorized():
        return jsonify(
            code="invalid_token",
            message="Authentication required.",
        ), 401

    @wraps(view)
    def wrapped(*args, **kwargs):
        authorization = request.headers.get(
            "Authorization", ""
        )

        parts = authorization.split()

        if (
            len(parts) != 2
            or parts[0].lower() != "bearer"
            or not parts[1]
        ):
            return unauthorized()

        token = parts[1]

        signing_secret = current_app.config.get(
            "JWT_SECRET_KEY"
        )

        if (
            not isinstance(signing_secret, str)
            or len(signing_secret.encode("utf-8")) < 32
        ):
            return unauthorized()

        try:
            claims = jwt.decode(
                token,
                signing_secret,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )

            subject = claims["sub"]

            if (
                not isinstance(subject, str)
                or re.fullmatch(r"[1-9][0-9]*", subject) is None
            ):
                return unauthorized()

            # SQLite INTEGER primary keys are signed 64-bit.
            if len(subject) > 19:
                return unauthorized()

            user_id = int(subject)

            if user_id > 9223372036854775807:
                return unauthorized()

        except jwt.ExpiredSignatureError:
            return jsonify(
                code="invalid_token",
                message="Token has expired.",
            ), 401

        except (
            jwt.InvalidTokenError,
            TypeError,
            ValueError,
            OverflowError,
        ):
            return unauthorized()

        user = db.session.get(User, user_id)

        if user is None:
            return unauthorized()

        g.user_id = user_id

        return view(*args, **kwargs)

    return wrapped


def _profile_response(user):
    """Serialize only the public fields of a User."""
    from datetime import timezone
    from flask import jsonify

    created_at = user.created_at

    if created_at.tzinfo is None:
        created_at = created_at.replace(
            tzinfo=timezone.utc
        )
    else:
        created_at = created_at.astimezone(
            timezone.utc
        )

    return jsonify(
        id=user.id,
        email=user.email,
        created_at=created_at.isoformat().replace(
            "+00:00", "Z"
        ),
    ), 200


def _profile_invalid_input(message):
    """Preserve the existing two-field validation contract."""
    from flask import jsonify

    return jsonify(
        code="invalid_input",
        message=message,
    ), 400


def _profile_duplicate_email():
    """Preserve the registration email-conflict contract."""
    from flask import jsonify

    return jsonify(
        code="duplicate_email",
        message="An account with this email already exists.",
    ), 409


def _profile_missing_user():
    """Reject an identity that no longer resolves to a User."""
    from flask import jsonify

    return jsonify(
        code="invalid_token",
        message="Authentication required.",
    ), 401


@auth.get("/users/me")
@require_auth
def get_profile():
    """Return the authenticated caller's public profile."""
    from flask import g, request

    from .extensions import db
    from .users import User

    if request.args or request.get_data(cache=True):
        return _profile_invalid_input(
            "Profile reads do not accept query parameters or a request body."
        )

    user = db.session.get(User, g.user_id)

    if user is None:
        return _profile_missing_user()

    return _profile_response(user)


@auth.patch("/users/me")
@require_auth
def update_profile():
    """Update only the authenticated caller's email address."""
    from flask import g, jsonify, request
    from sqlalchemy import select
    from sqlalchemy.exc import IntegrityError, SQLAlchemyError

    from .extensions import db
    from .users import User

    if request.args:
        return _profile_invalid_input(
            "Profile updates do not accept query parameters."
        )

    if not request.is_json:
        return _profile_invalid_input(
            "A JSON object containing only email is required."
        )

    payload = request.get_json(silent=True)

    if (
        not isinstance(payload, dict)
        or set(payload) != {"email"}
    ):
        return _profile_invalid_input(
            "A JSON object containing only email is required."
        )

    email = payload["email"]

    if not isinstance(email, str):
        return _profile_invalid_input(
            "Email must be a string."
        )

    email = email.strip().lower()

    if (
        not email
        or len(email) > EMAIL_MAX_LENGTH
        or EMAIL_PATTERN.fullmatch(email) is None
    ):
        return _profile_invalid_input(
            "Email must be a valid address of at most 254 characters."
        )

    user = db.session.get(User, g.user_id)

    if user is None:
        return _profile_missing_user()

    if email == user.email:
        return _profile_response(user)

    existing_user = db.session.execute(
        select(User).where(
            User.email == email,
            User.id != g.user_id,
        )
    ).scalar_one_or_none()

    if existing_user is not None:
        return _profile_duplicate_email()

    try:
        user.email = email
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return _profile_duplicate_email()

    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(
            code="database_error",
            message="Unable to update profile.",
        ), 500

    return _profile_response(user)


def require_admin(view):
    """Require an authenticated caller with the current admin role."""
    from functools import wraps

    from flask import g, jsonify

    from .extensions import db
    from .users import User

    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = getattr(g, "user_id", None)

        if type(user_id) is not int:
            return jsonify(
                code="invalid_token",
                message="Authentication required.",
            ), 401

        user = db.session.get(User, user_id)

        if user is None:
            return jsonify(
                code="invalid_token",
                message="Authentication required.",
            ), 401

        if user.role != "admin":
            return jsonify(
                code="forbidden",
                message="Administrator access required.",
            ), 403

        return view(*args, **kwargs)

    return wrapped


@auth.get("/admin/status")
@require_auth
@require_admin
def admin_status():
    """Return a minimal administrator-only operational status."""
    from flask import jsonify

    return jsonify(
        application="GTI Performance",
        status="operational",
        role="admin",
    ), 200
