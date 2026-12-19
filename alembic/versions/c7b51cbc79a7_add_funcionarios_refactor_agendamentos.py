"""add_funcionarios_refactor_agendamentos

Revision ID: c7b51cbc79a7
Revises: f6d032a7065e
Create Date: 2026-05-13 18:11:14.266641

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'c7b51cbc79a7'
down_revision: Union[str, Sequence[str], None] = 'f6d032a7065e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Criar tabela funcionarios
    op.create_table('funcionarios',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('empresa_id', sa.BigInteger(), nullable=False),
        sa.Column('nome', sa.Text(), nullable=False),
        sa.Column('telefone', sa.Text(), nullable=True),
        sa.Column('especialidade', sa.Text(), nullable=True),
        sa.Column('ativo', sa.Boolean(), nullable=False),
        sa.Column('criado_em', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['empresa_id'], ['barber.empresas.id']),
        sa.PrimaryKeyConstraint('id'),
        schema='barber'
    )
    op.create_index('ix_barber_funcionarios_id', 'funcionarios', ['id'], unique=False, schema='barber')

    # Adicionar colunas novas em agendamentos
    op.add_column('agendamentos', sa.Column('funcionario_id', sa.BigInteger(), nullable=True), schema='barber')
    op.add_column('agendamentos', sa.Column('inicio', sa.TIMESTAMP(timezone=True), nullable=True), schema='barber')
    op.add_column('agendamentos', sa.Column('fim', sa.TIMESTAMP(timezone=True), nullable=True), schema='barber')

    # Migrar data_hora para inicio
    op.execute("UPDATE barber.agendamentos SET inicio = data_hora, fim = data_hora + INTERVAL '30 minutes' WHERE inicio IS NULL")

    # Tornar inicio e fim obrigatorios
    op.alter_column('agendamentos', 'inicio', nullable=False, schema='barber')
    op.alter_column('agendamentos', 'fim', nullable=False, schema='barber')

    # Adicionar FK de funcionario_id
    op.create_foreign_key(None, 'agendamentos', 'funcionarios', ['funcionario_id'], ['id'], source_schema='barber', referent_schema='barber')

    # Remover coluna antiga data_hora
    op.drop_column('agendamentos', 'data_hora', schema='barber')


def downgrade() -> None:
    op.add_column('agendamentos', sa.Column('data_hora', sa.TIMESTAMP(timezone=True), nullable=True), schema='barber')
    op.execute("UPDATE barber.agendamentos SET data_hora = inicio")
    op.alter_column('agendamentos', 'data_hora', nullable=False, schema='barber')
    op.drop_constraint(None, 'agendamentos', schema='barber', type_='foreignkey')
    op.drop_column('agendamentos', 'fim', schema='barber')
    op.drop_column('agendamentos', 'inicio', schema='barber')
    op.drop_column('agendamentos', 'funcionario_id', schema='barber')
    op.drop_index('ix_barber_funcionarios_id', table_name='funcionarios', schema='barber')
    op.drop_table('funcionarios', schema='barber')
