from sqlalchemy import Column, BigInteger, Boolean, Text, ForeignKey, TIMESTAMP, Numeric, Integer, func
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Empresa(Base):
    __tablename__ = "empresas"
    __table_args__ = {"schema": "barber"}

    id = Column(BigInteger, primary_key=True, index=True)
    nome = Column(Text, nullable=False)
    email = Column(Text, nullable=False, unique=True)
    ativo = Column(Boolean, nullable=False, default=True)
    stripe_customer_id = Column(Text, nullable=True)
    whatsapp_phone_number_id = Column(Text, nullable=True, unique=True)
    plano_ativo = Column(Boolean, nullable=False, default=False)
    criado_em = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    slug = Column(Text, nullable=True, unique=True)
    telefone = Column(Text, nullable=True)
    endereco = Column(Text, nullable=True)
    descricao = Column(Text, nullable=True)
    horario_abertura = Column(Text, nullable=True, default="08:00")
    horario_fechamento = Column(Text, nullable=True, default="18:00")
    logo_url = Column(Text, nullable=True)
    formas_pagamento = Column(Text, nullable=True)

    usuarios = relationship("Usuario", back_populates="empresa")
    clientes = relationship("Cliente", back_populates="empresa")
    agendamentos = relationship("Agendamento", back_populates="empresa")
    funcionarios = relationship("Funcionario", back_populates="empresa")
    servicos = relationship("Servico", back_populates="empresa")


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = {"schema": "barber"}

    id = Column(BigInteger, primary_key=True, index=True)
    empresa_id = Column(BigInteger, ForeignKey("barber.empresas.id"), nullable=False)
    nome = Column(Text, nullable=False)
    email = Column(Text, nullable=False, unique=True)
    senha_hash = Column(Text, nullable=False)
    perfil = Column(Text, nullable=False)
    ativo = Column(Boolean, nullable=False, default=True)
    telefone = Column(Text, nullable=True)
    avatar_url = Column(Text, nullable=True)
    senha_temporaria = Column(Boolean, nullable=False, default=False)
    ultimo_login_em = Column(TIMESTAMP(timezone=True), nullable=True)
    criado_em = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    empresa = relationship("Empresa", back_populates="usuarios")


class Funcionario(Base):
    __tablename__ = "funcionarios"
    __table_args__ = {"schema": "barber"}

    id = Column(BigInteger, primary_key=True, index=True)
    empresa_id = Column(BigInteger, ForeignKey("barber.empresas.id"), nullable=False)
    nome = Column(Text, nullable=False)
    telefone = Column(Text, nullable=True)
    especialidade = Column(Text, nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    criado_em = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    empresa = relationship("Empresa", back_populates="funcionarios")
    agendamentos = relationship("Agendamento", back_populates="funcionario")


class Cliente(Base):
    __tablename__ = "clientes"
    __table_args__ = {"schema": "barber"}

    id = Column(BigInteger, primary_key=True, index=True)
    empresa_id = Column(BigInteger, ForeignKey("barber.empresas.id"), nullable=False)
    nome = Column(Text, nullable=False)
    telefone = Column(Text, nullable=True)
    email = Column(Text, nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    observacao = Column(Text, nullable=True)
    criado_em = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    empresa = relationship("Empresa", back_populates="clientes")
    agendamentos = relationship("Agendamento", back_populates="cliente")


class Servico(Base):
    __tablename__ = "servicos"
    __table_args__ = {"schema": "barber"}

    id = Column(BigInteger, primary_key=True, index=True)
    empresa_id = Column(BigInteger, ForeignKey("barber.empresas.id"), nullable=False)
    nome = Column(Text, nullable=False)
    duracao_min = Column(Integer, nullable=False, default=30)
    preco = Column(Numeric(10, 2), nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    criado_em = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    empresa = relationship("Empresa", back_populates="servicos")
    agendamentos = relationship("Agendamento", back_populates="servico_obj")


class Agendamento(Base):
    __tablename__ = "agendamentos"
    __table_args__ = {"schema": "barber"}

    id = Column(BigInteger, primary_key=True, index=True)
    empresa_id = Column(BigInteger, ForeignKey("barber.empresas.id"), nullable=False)
    cliente_id = Column(BigInteger, ForeignKey("barber.clientes.id"), nullable=False)
    funcionario_id = Column(BigInteger, ForeignKey("barber.funcionarios.id"), nullable=True)
    servico_id = Column(BigInteger, ForeignKey("barber.servicos.id"), nullable=True)

    inicio = Column(TIMESTAMP(timezone=True), nullable=False)
    fim = Column(TIMESTAMP(timezone=True), nullable=False)

    servico = Column(Text, nullable=True)
    observacao = Column(Text, nullable=True)
    status = Column(Text, nullable=False, default="confirmado")
    preco = Column(Numeric(10, 2), nullable=True)
    origem = Column(Text, nullable=True, default="manual")
    request_id = Column(Text, nullable=True)
    token_cancelamento = Column(Text, nullable=True)

    ativo = Column(Boolean, nullable=False, default=True)
    criado_em = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    empresa = relationship("Empresa", back_populates="agendamentos")
    cliente = relationship("Cliente", back_populates="agendamentos")
    funcionario = relationship("Funcionario", back_populates="agendamentos")
    servico_obj = relationship("Servico", foreign_keys=[servico_id], back_populates="agendamentos")


class MensagemWhatsapp(Base):
    __tablename__ = "mensagens_whatsapp"
    __table_args__ = {"schema": "barber"}

    id = Column(BigInteger, primary_key=True, index=True)
    empresa_id = Column(BigInteger, ForeignKey("barber.empresas.id"), nullable=False)
    cliente_id = Column(BigInteger, ForeignKey("barber.clientes.id"), nullable=False)
    direcao = Column(Text, nullable=False)
    origem = Column(Text, nullable=False, default="cliente")
    tipo = Column(Text, nullable=False, default="texto")
    conteudo = Column(Text, nullable=True)
    midia_url = Column(Text, nullable=True)
    whatsapp_message_id = Column(Text, nullable=True)
    criado_em = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())


class LogAgendamento(Base):
    __tablename__ = "logs_agendamento"
    __table_args__ = {"schema": "barber"}

    id = Column(BigInteger, primary_key=True, index=True)
    empresa_id = Column(BigInteger, nullable=True)
    request_id = Column(Text, nullable=True)
    cliente_nome = Column(Text, nullable=True)
    cliente_telefone = Column(Text, nullable=True)
    barbeiro_id = Column(BigInteger, nullable=True)
    servico = Column(Text, nullable=True)
    data_solicitada = Column(Text, nullable=True)
    hora_solicitada = Column(Text, nullable=True)
    inicio_calculado = Column(TIMESTAMP(timezone=True), nullable=True)
    fim_calculado = Column(TIMESTAMP(timezone=True), nullable=True)
    status_fluxo = Column(Text, nullable=True)
    status_http = Column(Integer, nullable=True)
    mensagem = Column(Text, nullable=True)
    payload = Column(Text, nullable=True)
    criado_em = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())