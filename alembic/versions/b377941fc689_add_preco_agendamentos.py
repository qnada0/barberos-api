"""add_preco_agendamentos

Revision ID: b377941fc689
Revises: 3f02473bae9a
Create Date: 2026-08-20 10:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'b377941fc689'
down_revision: Union[str, Sequence[str], None] = '3f02473bae9a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('agendamentos', sa.Column('preco', sa.Numeric(10, 2), nullable=True), schema='barber')


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('agendamentos', 'preco', schema='barber')
