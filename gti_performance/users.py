from .extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True,
        nullable=False,
    )

    email = db.Column(
        db.String(254),
        nullable=False,
        unique=True,
        index=True,
    )

    password_hash = db.Column(
        db.String(512),
        nullable=False,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp(),
    )

    role = db.Column(
        db.String(16),
        nullable=False,
        default="user",
        server_default="user",
    )

    __table_args__ = (
        db.CheckConstraint(
            "role IN ('user', 'admin')",
            name="ck_users_role",
        ),
    )

    performance_builds = db.relationship(
        "PerformanceBuild",
        back_populates="user",
    )
