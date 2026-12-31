"""Learning from email (DEC-115): a vendor's postal address, the vendor read from one of the company's own POs, and the
silent record of what the app would have accepted by itself, and the part numbers a person approved for a vendor

Revision ID: 0017
Revises: 0016
"""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"


def upgrade() -> None:
    op.add_column("vendor", sa.Column("address", sa.Text(), nullable=True))
    op.add_column("extraction", sa.Column("party", sa.Text(), nullable=True))
    op.add_column("extraction", sa.Column("clean_when_read", sa.Boolean(), nullable=True))
    op.add_column("extraction", sa.Column("accepted_in_bulk", sa.Boolean(), nullable=True))
    op.add_column("extraction", sa.Column("fields_changed", sa.Integer(), nullable=True))

    op.create_table(
        "vendor_part",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("vendor_id", sa.Integer(), nullable=False),
        sa.Column("their_item", sa.String(200), nullable=False),
        sa.Column("their_key", sa.String(200), nullable=False),
        sa.Column("our_item", sa.String(200), nullable=False),
        sa.Column("our_key", sa.String(200), nullable=False),
        sa.Column("state", sa.String(10), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=True),
        sa.Column("decided_by", sa.Integer(), nullable=True),
        sa.Column("decided_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("state in ('proposed', 'approved', 'declined')", name=op.f("ck_vendor_part_known_state")),
        sa.ForeignKeyConstraint(["vendor_id"], ["vendor.id"], name="fk_vendor_part_vendor_id_vendor",
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["source_document.id"],
                                name="fk_vendor_part_document_id_source_document", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["decided_by"], ["app_user.id"], name="fk_vendor_part_decided_by_app_user"),
        sa.PrimaryKeyConstraint("id", name="pk_vendor_part"),
        sa.UniqueConstraint("vendor_id", "their_key", "our_key", name="uq_vendor_part_vendor_id_their_key_our_key"),
    )
    op.create_index("ix_vendor_part_vendor_id", "vendor_part", ["vendor_id"])


def downgrade() -> None:
    op.drop_table("vendor_part")
    for name in ("fields_changed", "accepted_in_bulk", "clean_when_read", "party"):
        op.drop_column("extraction", name)
    op.drop_column("vendor", "address")
