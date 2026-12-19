"""add_observacao_clientes

Revision ID: b9c87e5614ca
Revises: b377941fc689
Create Date: 2026-08-28 10:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'b9c87e5614ca'
down_revision: Union[str, Sequence[str], None] = 'b377941fc689'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('clientes', sa.Column('observacao', sa.Text(), nullable=True), schema='barber')


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('clientes', 'observacao', schema='barber')
