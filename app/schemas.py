from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from datetime import datetime
from decimal import Decimal


# --- Auth ---

class LoginInput(BaseModel):
    email: EmailStr
    senha: str

class TokenPairOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshTokenInput(BaseModel):
    refresh_token: str

class MeOut(BaseModel):
    id: int
    empresa_id: int
    nome: str
    email: EmailStr
    perfil: str

    cliente_nome: Optional[str] = None
    funcionario_nome: Optional[str] = None
    servico_nome: Optional[str] = None
    class Config:
        from_attributes = True

class RegisterInput(BaseModel):
    nome: str
    email: EmailStr
    senha: str
    nome_empresa: str

class RegisterOut(BaseModel):
    msg: str
    empresa_id: int
    usuario_id: int


# --- Funcionarios ---

class FuncionarioCreate(BaseModel):
    nome: str
    telefone: Optional[str] = None
    especialidade: Optional[str] = None

class FuncionarioUpdate(BaseModel):
    nome: Optional[str] = None
    telefone: Optional[str] = None
    especialidade: Optional[str] = None

class FuncionarioOut(BaseModel):
    id: int
    empresa_id: int
    nome: str
    telefone: Optional[str] = None
    especialidade: Optional[str] = None
    ativo: bool

    cliente_nome: Optional[str] = None
    funcionario_nome: Optional[str] = None
    servico_nome: Optional[str] = None
    class Config:
        from_attributes = True


# --- Servicos ---

class ServicoCreate(BaseModel):
    nome: str
    duracao_min: int = 30
    preco: Optional[Decimal] = None

class ServicoUpdate(BaseModel):
    nome: Optional[str] = None
    duracao_min: Optional[int] = None
    preco: Optional[Decimal] = None

class ServicoOut(BaseModel):
    id: int
    empresa_id: int
    nome: str
    duracao_min: int
    preco: Optional[Decimal] = None
    ativo: bool

    cliente_nome: Optional[str] = None
    funcionario_nome: Optional[str] = None
    servico_nome: Optional[str] = None
    class Config:
        from_attributes = True


# --- Clientes ---

class ClienteCreate(BaseModel):
    nome: str
    telefone: Optional[str] = None
    email: Optional[str] = None
    observacao: Optional[str] = None

class ClienteUpdate(BaseModel):
    nome: Optional[str] = None
    telefone: Optional[str] = None
    email: Optional[str] = None
    observacao: Optional[str] = None

class ClienteOut(BaseModel):
    id: int
    empresa_id: int
    nome: str
    telefone: Optional[str] = None
    email: Optional[str] = None
    ativo: bool
    observacao: Optional[str] = None

    cliente_nome: Optional[str] = None
    funcionario_nome: Optional[str] = None
    servico_nome: Optional[str] = None
    class Config:
        from_attributes = True


# --- WhatsApp Conversas ---

class ConversaOut(BaseModel):
    id: int
    nome: str
    telefone: Optional[str] = None
    preview: Optional[str] = None
    ultima_mensagem_em: Optional[datetime] = None
    ultima_direcao: Optional[str] = None

    class Config:
        from_attributes = True

class MensagemWhatsappOut(BaseModel):
    id: int
    direcao: str
    origem: str
    tipo: str
    conteudo: Optional[str] = None
    criado_em: datetime

    class Config:
        from_attributes = True

class ConversaMensagensOut(BaseModel):
    mensagens: list[MensagemWhatsappOut]
    dentro_da_janela_24h: bool

class EnviarConversaRequest(BaseModel):
    texto: str

    @field_validator("texto")
    @classmethod
    def texto_nao_vazio(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("texto não pode ser vazio ou conter apenas espaços em branco")
        return v


# --- Agendamentos ---

class AgendamentoCreate(BaseModel):
    cliente_id: int
    funcionario_id: Optional[int] = None
    servico_id: Optional[int] = None
    inicio: datetime
    fim: datetime
    servico: Optional[str] = None
    observacao: Optional[str] = None
    origem: Optional[str] = "manual"

class AgendamentoUpdate(BaseModel):
    funcionario_id: Optional[int] = None
    servico_id: Optional[int] = None
    inicio: Optional[datetime] = None
    fim: Optional[datetime] = None
    servico: Optional[str] = None
    observacao: Optional[str] = None
    status: Optional[str] = None

class AgendamentoOut(BaseModel):
    id: int
    empresa_id: int
    cliente_id: int
    funcionario_id: Optional[int] = None
    servico_id: Optional[int] = None
    inicio: datetime
    fim: datetime
    servico: Optional[str] = None
    observacao: Optional[str] = None
    status: str
    origem: Optional[str] = None
    ativo: bool

    cliente_nome: Optional[str] = None
    funcionario_nome: Optional[str] = None
    servico_nome: Optional[str] = None
    class Config:
        from_attributes = True