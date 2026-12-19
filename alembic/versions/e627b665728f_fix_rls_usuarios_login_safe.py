"""fix_rls_usuarios_login_safe

Revision ID: e627b665728f
Revises: d2b32324904d
Create Date: 2026-08-14 20:01:22.582962
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'e627b665728f'
down_revision: Union[str, Sequence[str], None] = 'd2b32324904d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("DROP POLICY IF EXISTS tenant_isolation_usuarios ON barber.usuarios;")

    op.execute("""
        CREATE OR REPLACE FUNCTION barber.current_empresa_id_safe()
        RETURNS bigint AS $$
        DECLARE
          v text;
        BEGIN
          v := current_setting('app.current_empresa_id', true);
          IF v IS NULL OR v = '' THEN
            RETURN NULL;
          END IF;
          RETURN v::bigint;
        EXCEPTION WHEN OTHERS THEN
          RETURN NULL;
        END;
        $$ LANGUAGE plpgsql STABLE;
    """)

    op.execute("""
        CREATE POLICY tenant_isolation_usuarios
        ON barber.usuarios
        USING (empresa_id = barber.current_empresa_id_safe())
        WITH CHECK (empresa_id = barber.current_empresa_id_safe());
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP POLICY IF EXISTS tenant_isolation_usuarios ON barber.usuarios;")
    op.execute("DROP FUNCTION IF EXISTS barber.current_empresa_id_safe();")
    op.execute("""
        CREATE POLICY tenant_isolation_usuarios
        ON barber.usuarios
        USING (empresa_id = (current_setting('app.current_empresa_id', true))::bigint)
        WITH CHECK (empresa_id = (current_setting('app.current_empresa_id', true))::bigint);
    """)
