"""The model's own reply, kept when the app clears line numbers the document does not print (DEC-80 (5))

Revision ID: 0013
Revises: 0012
"""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"


def upgrade() -> None:
    op.add_column("extraction", sa.Column("model_answer", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("extraction", "model_answer")
