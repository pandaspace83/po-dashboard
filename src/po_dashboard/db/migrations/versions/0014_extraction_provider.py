"""Which AI provider read each document, and the reply's token count (DEC-98 (4))

Revision ID: 0014
Revises: 0013
"""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"


def upgrade() -> None:
    with op.batch_alter_table("extraction") as batch:
        batch.add_column(sa.Column("provider", sa.String(30), nullable=False, server_default="ollama"))
        batch.add_column(sa.Column("reply_tokens", sa.Integer(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("extraction") as batch:
        batch.drop_column("reply_tokens")
        batch.drop_column("provider")
