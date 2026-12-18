"""Microsoft sign-in (PT-B.2.2, ARCHITECTURE §19.3): a person's Microsoft object id, the break-glass mark, and how a
session began.

Columns are only added. Alembic's usual way of changing a SQLite table rebuilds it, and rebuilding `app_user` would
delete every session and blank the person on every audit row.

Revision ID: 0016
Revises: 0015
"""

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"


def upgrade() -> None:
    op.add_column("app_user", sa.Column("entra_oid", sa.String(36), nullable=True))
    op.add_column("app_user", sa.Column("break_glass", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index("uq_app_user_entra_oid", "app_user", ["entra_oid"], unique=True)
    op.add_column("session", sa.Column("began", sa.String(12), nullable=False, server_default="password"))


def downgrade() -> None:
    op.drop_column("session", "began")
    op.drop_index("uq_app_user_entra_oid", "app_user")
    op.drop_column("app_user", "break_glass")
    op.drop_column("app_user", "entra_oid")
