"""fix_rls_usuarios_permitir_login_sem_tenant

Revision ID: 3f02473bae9a
Revises: e627b665728f
Create Date: 2026-08-19 14:56:21.350315
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '3f02473bae9a'
down_revision: Union[str, Sequence[str], None] = 'e627b665728f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("DROP POLICY IF EXISTS tenant_isolation_usuarios ON barber.usuarios;")
    op.execute("""
        CREATE POLICY tenant_isolation_usuarios
        ON barber.usuarios
        USING (
          empresa_id = barber.current_empresa_id_safe()
          OR barber.current_empresa_id_safe() IS NULL
        )
        WITH CHECK (
          empresa_id = barber.current_empresa_id_safe()
          OR barber.current_empresa_id_safe() IS NULL
        );
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP POLICY IF EXISTS tenant_isolation_usuarios ON barber.usuarios;")
    op.execute("""
        CREATE POLICY tenant_isolation_usuarios
        ON barber.usuarios
        USING (empresa_id = barber.current_empresa_id_safe())
        WITH CHECK (empresa_id = barber.current_empresa_id_safe());
    """)
