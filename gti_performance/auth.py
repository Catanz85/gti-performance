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
