"""add whatsapp_phone_number_id em empresas

Revision ID: e11147de8bc0
Revises: 713a8aa0f70b
Create Date: 2026-07-17 15:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e11147de8bc0'
down_revision: Union[str, Sequence[str], None] = '713a8aa0f70b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('empresas', sa.Column('whatsapp_phone_number_id', sa.Text(), nullable=True), schema='barber')
    op.create_index(
        'ix_empresas_whatsapp_phone_number_id',
        'empresas',
        ['whatsapp_phone_number_id'],
        unique=True,
        schema='barber',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_empresas_whatsapp_phone_number_id', table_name='empresas', schema='barber')
    op.drop_column('empresas', 'whatsapp_phone_number_id', schema='barber')
