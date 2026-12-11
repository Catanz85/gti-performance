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
