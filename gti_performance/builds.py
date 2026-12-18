from datetime import datetime, timezone

from .extensions import db


class PerformanceBuild(db.Model):
    __tablename__ = "performance_builds"

    id = db.Column(db.Integer, primary_key=True)

    build_name = db.Column(
        db.String(100), nullable=False
    )

    model_year = db.Column(
        db.Integer, nullable=False
    )

    engine_code = db.Column(
        db.String(10), nullable=False
    )

    displacement_liters = db.Column(
        db.Float, nullable=False
    )

    aspiration = db.Column(
        db.String(30), nullable=False
    )

    horsepower = db.Column(
        db.Integer, nullable=False
    )

    torque_lb_ft = db.Column(
        db.Integer, nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_performance_builds_user_id",
        ),
        nullable=False,
    )

    __table_args__ = (
        db.CheckConstraint(
            "length(trim(build_name)) > 0",
            name="ck_build_name_not_empty",
        ),
        db.CheckConstraint(
            "displacement_liters > 0",
            name="ck_positive_displacement",
        ),
        db.CheckConstraint(
            "horsepower > 0",
            name="ck_positive_horsepower",
        ),
        db.CheckConstraint(
            "torque_lb_ft > 0",
            name="ck_positive_torque",
        ),
    )

    user = db.relationship(
        "User",
        back_populates="performance_builds",
    )
