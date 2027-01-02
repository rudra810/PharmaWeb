"""add_company_is_demo_and_batch_manufacturing_date

Revision ID: b7c4e91a2d30
Revises: da38f3a5aef3
Create Date: 2027-01-02 12:45:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7c4e91a2d30"
down_revision: Union[str, None] = "da38f3a5aef3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("companies", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch_op.create_index("ix_companies_is_demo", ["is_demo"], unique=False)

    with op.batch_alter_table("medicine_batches", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("manufacturing_date", sa.Date(), nullable=True)
        )


def downgrade() -> None:
    with op.batch_alter_table("medicine_batches", schema=None) as batch_op:
        batch_op.drop_column("manufacturing_date")

    with op.batch_alter_table("companies", schema=None) as batch_op:
        batch_op.drop_index("ix_companies_is_demo")
        batch_op.drop_column("is_demo")
