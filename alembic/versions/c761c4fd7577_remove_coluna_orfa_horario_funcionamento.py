"""remove coluna orfa horario_funcionamento

Revision ID: c761c4fd7577
Revises: e11147de8bc0
Create Date: 2026-07-17 15:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c761c4fd7577'
down_revision: Union[str, Sequence[str], None] = 'e11147de8bc0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_column('empresas', 'horario_funcionamento', schema='barber')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column('empresas', sa.Column('horario_funcionamento', sa.Text(), nullable=True), schema='barber')
