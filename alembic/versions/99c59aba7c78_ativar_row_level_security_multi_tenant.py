"""ativar row level security multi-tenant

Revision ID: 99c59aba7c78
Revises: c761c4fd7577
Create Date: 2026-07-27 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = '99c59aba7c78'
down_revision: Union[str, Sequence[str], None] = 'c761c4fd7577'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABELAS_NOT_NULL = ["usuarios", "funcionarios", "clientes", "servicos", "agendamentos"]
TABELA_NULLABLE = "logs_agendamento"


def upgrade() -> None:
    """Upgrade schema."""
    for tabela in TABELAS_NOT_NULL:
        op.execute(f"ALTER TABLE barber.{tabela} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE barber.{tabela} FORCE ROW LEVEL SECURITY")
        op.execute(f"""
            CREATE POLICY tenant_isolation_{tabela} ON barber.{tabela}
            USING (empresa_id = current_setting('app.current_empresa_id', true)::bigint)
            WITH CHECK (empresa_id = current_setting('app.current_empresa_id', true)::bigint)
        """)

    op.execute(f"ALTER TABLE barber.{TABELA_NULLABLE} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE barber.{TABELA_NULLABLE} FORCE ROW LEVEL SECURITY")
    op.execute(f"""
        CREATE POLICY tenant_isolation_{TABELA_NULLABLE} ON barber.{TABELA_NULLABLE}
        USING (empresa_id IS NOT NULL AND empresa_id = current_setting('app.current_empresa_id', true)::bigint)
        WITH CHECK (empresa_id IS NOT NULL AND empresa_id = current_setting('app.current_empresa_id', true)::bigint)
    """)


def downgrade() -> None:
    """Downgrade schema."""
    todas_tabelas = TABELAS_NOT_NULL + [TABELA_NULLABLE]
    for tabela in todas_tabelas:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{tabela} ON barber.{tabela}")
        op.execute(f"ALTER TABLE barber.{tabela} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE barber.{tabela} DISABLE ROW LEVEL SECURITY")
