"""The rest of each model call's record (DEC-98 (4), ARCHITECTURE §18.6): cache tokens, retries, the provider's request
id and why the reply stopped

Revision ID: 0015
Revises: 0014
"""

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"


def upgrade() -> None:
    with op.batch_alter_table("extraction") as batch:
        batch.add_column(sa.Column("cache_read_tokens", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("cache_write_tokens", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("retries", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("request_id", sa.String(100), nullable=True))
        batch.add_column(sa.Column("stop_reason", sa.String(30), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("extraction") as batch:
        for name in ("stop_reason", "request_id", "retries", "cache_write_tokens", "cache_read_tokens"):
            batch.drop_column(name)
