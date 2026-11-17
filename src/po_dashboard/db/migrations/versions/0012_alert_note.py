"""A note on an alert (PD-5.2): Contacted keeps what the buyer said, shown in the Follow-ups queue

Revision ID: 0012
Revises: 0011
"""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"


def upgrade() -> None:
    op.add_column("alert", sa.Column("note", sa.String(500), nullable=True))


def downgrade() -> None:
    op.drop_column("alert", "note")
