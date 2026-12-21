"""initial schema: orders, order_items, status_history

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("number", sa.String(100), server_default="ЗК-001"),
        sa.Column("created_at", sa.String(50)),
        sa.Column("status", sa.String(100), server_default="Подбор товаров"),
        sa.Column("currency", sa.String(10), server_default="RUB"),
        sa.Column("payment_status", sa.String(50), nullable=True),
        sa.Column("processed_count", sa.Integer(), nullable=True),
        sa.Column("total_count", sa.Integer(), nullable=True),
        sa.Column("raw_payload", sa.Text(), server_default="{}"),
    )
    op.create_table(
        "order_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "order_id",
            sa.Integer(),
            sa.ForeignKey("orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sku", sa.String(100), server_default=""),
        sa.Column("name", sa.String(500), server_default=""),
        sa.Column("supplier_name", sa.String(500), nullable=True),
        sa.Column("unit", sa.String(50), server_default="шт"),
        sa.Column("quantity", sa.Float(), server_default="0"),
        sa.Column("price", sa.Float(), server_default="0"),
        sa.Column("total", sa.Float(), server_default="0"),
        sa.Column("shipping_eta", sa.String(200), nullable=True),
        sa.Column("item_status", sa.String(50), server_default="matched"),
    )
    op.create_table(
        "status_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "order_id",
            sa.Integer(),
            sa.ForeignKey("orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(100), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.String(50)),
    )


def downgrade() -> None:
    op.drop_table("status_history")
    op.drop_table("order_items")
    op.drop_table("orders")
