from .auth import require_auth
from flask import Blueprint, jsonify, current_app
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
