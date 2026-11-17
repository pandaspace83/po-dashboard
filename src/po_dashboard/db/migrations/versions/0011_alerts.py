"""Stored alerts from the rules engine (PD-5.1, DEC-75)

A new table only. The thresholds need no table: they are `setting` rows (migration 0010), and a missing row means the
default (ledger/thresholds.py).

Revision ID: 0011
Revises: 0010
"""

import sqlalchemy as sa
from alembic import op

from po_dashboard.db.base import UTCDateTime

revision = "0011"
down_revision = "0010"

RULES = "rule in ('no_ack', 'overdue', 'date_slip', 'unconfirmed_balance', 'shipment_late', 'due_soon')"
STATES = "state in ('open', 'contacted', 'snoozed', 'dismissed', 'cleared')"


def upgrade() -> None:
    op.create_table(
        "alert",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.Column("rule", sa.String(24), nullable=False),
        sa.Column("po_id", sa.Integer(), nullable=False),
        sa.Column("po_line_id", sa.Integer(), nullable=True),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("basis", sa.String(200), nullable=False),
        sa.Column("quiet_until", sa.Date(), nullable=True),
        sa.Column("first_seen", UTCDateTime(), nullable=False),
        sa.Column("last_changed", UTCDateTime(), nullable=False),
        sa.Column("cleared_at", UTCDateTime(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.CheckConstraint(RULES, name="ck_alert_rule_known"),
        sa.CheckConstraint(STATES, name="ck_alert_state_known"),
        sa.CheckConstraint("(rule in ('no_ack')) = (po_line_id is null)", name="ck_alert_per_po_or_per_line"),
        sa.CheckConstraint(
            "(state in ('contacted', 'snoozed')) = (quiet_until is not null)", name="ck_alert_quiet_has_a_date"
        ),
        sa.CheckConstraint("(state = 'cleared') = (cleared_at is not null)", name="ck_alert_cleared_has_a_time"),
        sa.ForeignKeyConstraint(
            ["po_id"], ["purchase_order.id"], name="fk_alert_po_id_purchase_order", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["po_line_id"], ["po_line.id"], name="fk_alert_po_line_id_po_line", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_alert"),
        sa.UniqueConstraint("rule", "po_line_id", name="uq_alert_rule_po_line_id"),
    )
    op.create_index("ix_alert_po_id", "alert", ["po_id"])
    op.create_index("ix_alert_po_line_id", "alert", ["po_line_id"])
    op.create_index(
        "uq_alert_rule_po_id_whole_po", "alert", ["rule", "po_id"], unique=True,
        sqlite_where=sa.text("po_line_id is null"),
    )  # fmt: skip


def downgrade() -> None:
    op.drop_table("alert")
