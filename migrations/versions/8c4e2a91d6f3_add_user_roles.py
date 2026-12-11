"""Add non-null user roles with secure defaults.

Revision ID: 8c4e2a91d6f3
Revises: ff02601c74e5
"""

from alembic import op
import sqlalchemy as sa


revision = "8c4e2a91d6f3"
down_revision = "ff02601c74e5"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "role",
                sa.String(length=16),
                nullable=False,
                server_default=sa.text("'user'"),
            )
        )

        batch_op.create_check_constraint(
            "ck_users_role",
            "role IN ('user', 'admin')",
        )


def downgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint(
            "ck_users_role",
            type_="check",
        )

        batch_op.drop_column("role")
