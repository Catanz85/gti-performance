import math
from datetime import timezone

from .auth import require_auth
from flask import Blueprint, jsonify, current_app, g, request
from sqlalchemy import select, func
from sqlalchemy.exc import SQLAlchemyError

from .extensions import db
from .builds import PerformanceBuild


performance = Blueprint("performance", __name__)


@performance.get("/build-summary")
@require_auth
def build_summary():
    try:
        build_count = db.session.scalar(
            select(func.count(PerformanceBuild.id))
        )

        return jsonify({
            "application": "GTI Performance",
            "platform": "MK3 GTI VR6",
            "status": "operational",
            "configuration": current_app.config["APP_CONFIG"],
            "database": "connected",
            "build_count": build_count,
        }), 200

    except SQLAlchemyError:
        current_app.logger.error(
            "Unable to retrieve performance build summary."
        )

        return jsonify({
            "application": "GTI Performance",
            "status": "unavailable",
            "error": "Database operation failed",
        }), 503


@performance.get("/health")
def health():
    """Return application availability without database access."""
    return jsonify({"status": "ok"}), 200

_BUILD_FIELDS = {
    "build_name",
    "model_year",
    "engine_code",
    "displacement_liters",
    "aspiration",
    "horsepower",
    "torque_lb_ft",
}


def _build_invalid_input(message):
    """Preserve the existing validation error contract."""
    return jsonify(
        code="invalid_input",
        message=message,
    ), 400


def _validate_build_payload(payload):
    """Validate and normalize the approved create fields."""
    if not isinstance(payload, dict):
        raise ValueError(
            "Request body must be a JSON object."
        )

    if set(payload) != _BUILD_FIELDS:
        raise ValueError(
            "Request must contain exactly build_name, model_year, "
            "engine_code, displacement_liters, aspiration, "
            "horsepower, and torque_lb_ft."
        )

    validated = {}

    for field, max_length in (
        ("build_name", 100),
        ("engine_code", 10),
        ("aspiration", 30),
    ):
        value = payload[field]

        if not isinstance(value, str):
            raise ValueError(
                f"{field} must be a string."
            )

        value = value.strip()

        if not value or len(value) > max_length:
            raise ValueError(
                f"{field} must contain between "
                f"1 and {max_length} characters."
            )

        validated[field] = value

    for field in (
        "model_year",
        "horsepower",
        "torque_lb_ft",
    ):
        value = payload[field]

        if type(value) is not int:
            raise ValueError(
                f"{field} must be an integer."
            )

        if not -(2**63) <= value <= 2**63 - 1:
            raise ValueError(
                f"{field} is outside the supported integer range."
            )

        if field != "model_year" and value <= 0:
            raise ValueError(
                f"{field} must be greater than zero."
            )

        validated[field] = value

    displacement = payload["displacement_liters"]

    if type(displacement) not in (int, float):
        raise ValueError(
            "displacement_liters must be a number."
        )

    try:
        displacement = float(displacement)
    except (ValueError, OverflowError):
        raise ValueError(
            "displacement_liters must be a finite number."
        ) from None

    if not math.isfinite(displacement) or displacement <= 0:
        raise ValueError(
            "displacement_liters must be finite "
            "and greater than zero."
        )

    validated["displacement_liters"] = displacement

    return validated


def _serialize_performance_build(build):
    """Serialize only the approved build fields."""
    created_at = build.created_at

    if created_at.tzinfo is None:
        created_at = created_at.replace(
            tzinfo=timezone.utc
        )
    else:
        created_at = created_at.astimezone(
            timezone.utc
        )

    return {
        "id": build.id,
        "build_name": build.build_name,
        "model_year": build.model_year,
        "engine_code": build.engine_code,
        "displacement_liters": build.displacement_liters,
        "aspiration": build.aspiration,
        "horsepower": build.horsepower,
        "torque_lb_ft": build.torque_lb_ft,
        "created_at": created_at.isoformat().replace(
            "+00:00", "Z"
        ),
        "user_id": build.user_id,
    }


@performance.post("/performance-builds")
@require_auth
def create_performance_build():
    """Create a performance build owned by the authenticated caller."""
    if not request.is_json:
        return _build_invalid_input(
            "Request body must be a JSON object."
        )

    payload = request.get_json(silent=True)

    try:
        validated = _validate_build_payload(payload)
    except ValueError as exc:
        return _build_invalid_input(str(exc))

    try:
        build = PerformanceBuild(
            **validated,
            user_id=g.user_id,
        )

        db.session.add(build)
        db.session.flush()

        response = _serialize_performance_build(build)

        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        current_app.logger.error(
            "Unable to create performance build."
        )

        return jsonify(
            code="database_error",
            message="Unable to create performance build.",
        ), 500

    return jsonify(response), 201


def _parse_build_pagination():
    """Validate page-based collection query parameters."""
    values = {}

    for name, default in (
        ("page", "1"),
        ("per_page", "10"),
    ):
        raw = request.args.get(name, default)

        if not raw or not raw.isascii() or not raw.isdecimal():
            raise ValueError(
                f"{name} must be a positive integer."
            )

        try:
            value = int(raw)
        except ValueError:
            raise ValueError(
                f"{name} is outside the supported integer range."
            ) from None

        if value < 1:
            raise ValueError(
                f"{name} must be a positive integer."
            )

        values[name] = value

    if values["per_page"] > 50:
        raise ValueError(
            "per_page must not exceed 50."
        )

    max_page = (2**63 - 1) // 50 + 1

    if values["page"] > max_page:
        raise ValueError(
            f"page must not exceed {max_page}."
        )

    return values["page"], values["per_page"]


@performance.get("/performance-builds")
@require_auth
def list_performance_builds():
    """Return a bounded page of the authenticated caller's builds."""
    try:
        page, per_page = _parse_build_pagination()
    except ValueError as exc:
        return _build_invalid_input(str(exc))

    try:
        owned = PerformanceBuild.user_id == g.user_id

        total = db.session.scalar(
            select(func.count(PerformanceBuild.id)).where(owned)
        )

        pages = (total + per_page - 1) // per_page

        if page > pages:
            response = []
        else:
            offset = (page - 1) * per_page

            builds = db.session.scalars(
                select(PerformanceBuild)
                .where(owned)
                .order_by(PerformanceBuild.id.asc())
                .limit(per_page)
                .offset(offset)
            ).all()

            response = [
                _serialize_performance_build(build)
                for build in builds
            ]

    except SQLAlchemyError:
        db.session.rollback()

        current_app.logger.error(
            "Unable to list performance builds."
        )

        return jsonify(
            code="database_error",
            message="Unable to list performance builds.",
        ), 500

    return jsonify(
        performance_builds=response,
        pagination={
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": pages,
        },
    ), 200


def _validate_build_id(build_id):
    """Reject resource IDs outside SQLite's integer range."""
    if build_id < 0 or build_id > 2**63 - 1:
        return _build_invalid_input(
            "Resource ID is outside the supported integer range."
        )

    return None


@performance.get("/performance-builds/<int:build_id>")
@require_auth
def get_performance_build(build_id):
    """Return a single performance build owned by the caller."""
    validation_error = _validate_build_id(build_id)
    if validation_error is not None:
        return validation_error

    try:
        build = db.session.scalar(
            select(PerformanceBuild).where(
                PerformanceBuild.id == build_id,
                PerformanceBuild.user_id == g.user_id,
            )
        )

        if build is None:
            return jsonify(
                code="build_not_found",
                message="Performance build not found.",
            ), 404

        response = _serialize_performance_build(build)

    except SQLAlchemyError:
        db.session.rollback()

        current_app.logger.error(
            "Unable to retrieve performance build."
        )

        return jsonify(
            code="database_error",
            message="Unable to retrieve performance build.",
        ), 500

    return jsonify(response), 200


@performance.patch("/performance-builds/<int:build_id>")
@require_auth
def update_performance_build(build_id):
    """Partially update a performance build owned by the caller."""
    validation_error = _validate_build_id(build_id)
    if validation_error is not None:
        return validation_error

    try:
        build = db.session.scalar(
            select(PerformanceBuild).where(
                PerformanceBuild.id == build_id,
                PerformanceBuild.user_id == g.user_id,
            )
        )

        if build is None:
            return jsonify(
                code="build_not_found",
                message="Performance build not found.",
            ), 404

        if not request.is_json:
            return _build_invalid_input(
                "Request body must be a JSON object."
            )

        payload = request.get_json(silent=True)

        if not isinstance(payload, dict) or not payload:
            return _build_invalid_input(
                "Request must contain at least one mutable build field."
            )

        if not set(payload).issubset(_BUILD_FIELDS):
            return _build_invalid_input(
                "Request contains unknown or immutable build fields."
            )

        merged = {
            field: getattr(build, field)
            for field in _BUILD_FIELDS
        }
        merged.update(payload)

        try:
            validated = _validate_build_payload(merged)
        except ValueError as exc:
            return _build_invalid_input(str(exc))

        for field in payload:
            setattr(build, field, validated[field])

        db.session.flush()

        response = _serialize_performance_build(build)

        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        current_app.logger.error(
            "Unable to update performance build."
        )

        return jsonify(
            code="database_error",
            message="Unable to update performance build.",
        ), 500

    return jsonify(response), 200


@performance.delete("/performance-builds/<int:build_id>")
@require_auth
def delete_performance_build(build_id):
    """Permanently delete a performance build owned by the caller."""
    validation_error = _validate_build_id(build_id)
    if validation_error is not None:
        return validation_error

    try:
        build = db.session.scalar(
            select(PerformanceBuild).where(
                PerformanceBuild.id == build_id,
                PerformanceBuild.user_id == g.user_id,
            )
        )

        if build is None:
            return jsonify(
                code="build_not_found",
                message="Performance build not found.",
            ), 404

        db.session.delete(build)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        current_app.logger.error(
            "Unable to delete performance build."
        )

        return jsonify(
            code="database_error",
            message="Unable to delete performance build.",
        ), 500

    return "", 204
