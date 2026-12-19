"""add formas_pagamento em empresas (stub - coluna ja existe no banco)

Revision ID: e6dd7297d76e
Revises: 99c59aba7c78
Create Date: 2026-08-11
"""
from alembic import op
import sqlalchemy as sa


revision = 'e6dd7297d76e'
down_revision = '99c59aba7c78'
branch_labels = None
depends_on = None


def upgrade():
    # Stub: a coluna formas_pagamento ja foi aplicada manualmente no banco
    # anteriormente. Este arquivo apenas reconecta o historico do Alembic.
    pass


def downgrade():
    pass
