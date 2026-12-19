"""add_servicos_logs_refactor_agendamentos

Revision ID: 77ace45c72dc
Revises: c7b51cbc79a7
Create Date: 2026-05-13 20:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '77ace45c72dc'
down_revision: Union[str, Sequence[str], None] = 'c7b51cbc79a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Criar tabela servicos
    op.create_table('servicos',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('empresa_id', sa.BigInteger(), nullable=False),
        sa.Column('nome', sa.Text(), nullable=False),
        sa.Column('duracao_min', sa.Integer(), nullable=False, server_default='30'),
        sa.Column('preco', sa.Numeric(10, 2), nullable=True),
        sa.Column('ativo', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('criado_em', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['empresa_id'], ['barber.empresas.id']),
        sa.PrimaryKeyConstraint('id'),
        schema='barber'
    )
    op.create_index('ix_barber_servicos_id', 'servicos', ['id'], unique=False, schema='barber')

    # Criar tabela logs_agendamento
    op.create_table('logs_agendamento',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('empresa_id', sa.BigInteger(), nullable=True),
        sa.Column('request_id', sa.Text(), nullable=True),
        sa.Column('cliente_nome', sa.Text(), nullable=True),
        sa.Column('cliente_telefone', sa.Text(), nullable=True),
        sa.Column('barbeiro_id', sa.BigInteger(), nullable=True),
        sa.Column('servico', sa.Text(), nullable=True),
        sa.Column('data_solicitada', sa.Text(), nullable=True),
        sa.Column('hora_solicitada', sa.Text(), nullable=True),
        sa.Column('inicio_calculado', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('fim_calculado', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('status_fluxo', sa.Text(), nullable=True),
        sa.Column('status_http', sa.Integer(), nullable=True),
        sa.Column('mensagem', sa.Text(), nullable=True),
        sa.Column('payload', sa.Text(), nullable=True),
        sa.Column('criado_em', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        schema='barber'
    )
    op.create_index('ix_barber_logs_agendamento_id', 'logs_agendamento', ['id'], unique=False, schema='barber')

    # Adicionar colunas em agendamentos
    op.add_column('agendamentos', sa.Column('servico_id', sa.BigInteger(), nullable=True), schema='barber')
    op.add_column('agendamentos', sa.Column('origem', sa.Text(), nullable=True, server_default='manual'), schema='barber')
    op.add_column('agendamentos', sa.Column('request_id', sa.Text(), nullable=True), schema='barber')

    # FK de servico_id
    op.create_foreign_key(None, 'agendamentos', 'servicos', ['servico_id'], ['id'], source_schema='barber', referent_schema='barber')

    # Unique constraint para idempotencia no n8n
    op.create_unique_constraint('uq_agendamentos_empresa_request', 'agendamentos', ['empresa_id', 'request_id'], schema='barber')

    # Unique constraint em clientes para upsert do n8n
    op.create_unique_constraint('uq_clientes_empresa_telefone', 'clientes', ['empresa_id', 'telefone'], schema='barber')


def downgrade() -> None:
    op.drop_constraint('uq_clientes_empresa_telefone', 'clientes', schema='barber', type_='unique')
    op.drop_constraint('uq_agendamentos_empresa_request', 'agendamentos', schema='barber', type_='unique')
    op.drop_constraint(None, 'agendamentos', schema='barber', type_='foreignkey')
    op.drop_column('agendamentos', 'request_id', schema='barber')
    op.drop_column('agendamentos', 'origem', schema='barber')
    op.drop_column('agendamentos', 'servico_id', schema='barber')
    op.drop_index('ix_barber_logs_agendamento_id', table_name='logs_agendamento', schema='barber')
    op.drop_table('logs_agendamento', schema='barber')
    op.drop_index('ix_barber_servicos_id', table_name='servicos', schema='barber')
    op.drop_table('servicos', schema='barber')
