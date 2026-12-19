"""add mensagens_whatsapp

Revision ID: d2b32324904d
Revises: 
Create Date: 2026-08-11
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd2b32324904d'
down_revision = 'e6dd7297d76e'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'mensagens_whatsapp',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('empresa_id', sa.BigInteger(), sa.ForeignKey('barber.empresas.id'), nullable=False),
        sa.Column('cliente_id', sa.BigInteger(), sa.ForeignKey('barber.clientes.id'), nullable=False),
        sa.Column('direcao', sa.Text(), nullable=False),
        sa.Column('origem', sa.Text(), nullable=False, server_default='cliente'),
        sa.Column('tipo', sa.Text(), nullable=False, server_default='texto'),
        sa.Column('conteudo', sa.Text(), nullable=True),
        sa.Column('midia_url', sa.Text(), nullable=True),
        sa.Column('whatsapp_message_id', sa.Text(), nullable=True),
        sa.Column('criado_em', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        schema='barber',
    )

    op.create_index(
        'ix_mensagens_empresa_cliente_criado',
        'mensagens_whatsapp',
        ['empresa_id', 'cliente_id', 'criado_em'],
        schema='barber',
    )

    op.execute("ALTER TABLE barber.mensagens_whatsapp ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE barber.mensagens_whatsapp FORCE ROW LEVEL SECURITY;")
    op.execute("""
        CREATE POLICY tenant_isolation_mensagens_whatsapp
        ON barber.mensagens_whatsapp
        USING (empresa_id = (current_setting('app.current_empresa_id', true))::bigint)
        WITH CHECK (empresa_id = (current_setting('app.current_empresa_id', true))::bigint);
    """)


def downgrade():
    op.execute("DROP POLICY IF EXISTS tenant_isolation_mensagens_whatsapp ON barber.mensagens_whatsapp;")
    op.drop_index('ix_mensagens_empresa_cliente_criado', table_name='mensagens_whatsapp', schema='barber')
    op.drop_table('mensagens_whatsapp', schema='barber')
