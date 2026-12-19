"""add horario e endereco em empresas

Revision ID: 713a8aa0f70b
Revises: 77ace45c72dc
Create Date: 2026-07-17 14:54:51.294102

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '713a8aa0f70b'
down_revision: Union[str, Sequence[str], None] = '77ace45c72dc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('empresas', sa.Column('horario_funcionamento', sa.Text(), nullable=True), schema='barber')
    op.add_column('empresas', sa.Column('endereco', sa.Text(), nullable=True), schema='barber')


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('empresas', 'endereco', schema='barber')
    op.drop_column('empresas', 'horario_funcionamento', schema='barber')
