"""Add email sign-in and preserve legacy logins.

Revision ID: ae749bc560d2
Revises: 001
"""

from alembic import op
import sqlalchemy as sa

revision = "ae749bc560d2"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.alter_column("username", existing_type=sa.String(50), nullable=True)
        batch.add_column(sa.Column("email", sa.String(254), nullable=True))
        batch.create_index("ix_users_email", ["email"], unique=True)


def downgrade() -> None:
    # Revision 001 cannot represent accounts that only have an email.
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM users WHERE email IS NOT NULL")):
        raise RuntimeError("В базе есть аккаунты с email. Откат к 001 приведёт к потере данных.")
    with op.batch_alter_table("users") as batch:
        batch.drop_index("ix_users_email")
        batch.drop_column("email")
        batch.alter_column("username", existing_type=sa.String(50), nullable=False)
