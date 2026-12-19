from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import date
from sqlalchemy import Date

from app.deps import get_db, get_current_user
from app.models import Usuario, Cliente, Agendamento, Funcionario, Servico
from app.schemas import AgendamentoCreate, AgendamentoUpdate, AgendamentoOut
from app.models import Empresa
from app.services.whatsapp_service import enviar_mensagem_template
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agendamentos", tags=["agendamentos"])

def verificar_conflito(db, empresa_id, funcionario_id, inicio, fim, excluir_id=None):
    if not funcionario_id:
        return False
    query = db.query(Agendamento).filter(
        Agendamento.empresa_id == empresa_id,
        Agendamento.funcionario_id == funcionario_id,
        Agendamento.ativo.is_(True),
        Agendamento.status.notin_(["cancelado"]),
        Agendamento.inicio < fim,
        Agendamento.fim > inicio,
    )
    if excluir_id:
        query = query.filter(Agendamento.id != excluir_id)
    return query.first() is not None

def enrich(a: Agendamento, db: Session):
    out = AgendamentoOut.model_validate(a)
    if a.cliente_id:
        c = db.query(Cliente).filter(Cliente.id == a.cliente_id).first()
        out.cliente_nome = c.nome if c else None
    if a.funcionario_id:
        f = db.query(Funcionario).filter(Funcionario.id == a.funcionario_id).first()
        out.funcionario_nome = f.nome if f else None
    if a.servico_id:
        s = db.query(Servico).filter(Servico.id == a.servico_id).first()
        out.servico_nome = s.nome if s else None
    return out

@router.post("/", response_model=AgendamentoOut)
def criar_agendamento(payload: AgendamentoCreate, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    cliente = db.query(Cliente).filter(Cliente.id == payload.cliente_id, Cliente.empresa_id == user.empresa_id, Cliente.ativo.is_(True)).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    if verificar_conflito(db, user.empresa_id, payload.funcionario_id, payload.inicio, payload.fim):
        raise HTTPException(status_code=409, detail="Conflito de horário — este funcionário já tem agendamento neste período")

    servico_id = getattr(payload, "servico_id", None)
    preco = None
    if servico_id:
        servico_obj = db.query(Servico).filter(Servico.id == servico_id, Servico.empresa_id == user.empresa_id).first()
        preco = servico_obj.preco if servico_obj else None

    a = Agendamento(
        empresa_id=user.empresa_id,
        cliente_id=payload.cliente_id,
        funcionario_id=getattr(payload, "funcionario_id", None),
        servico_id=servico_id,
        inicio=payload.inicio,
        fim=payload.fim,
        servico=getattr(payload, "servico", None),
        observacao=getattr(payload, "observacao", None),
        status="confirmado",
        preco=preco,
    )
    db.add(a); db.commit(); db.refresh(a)

    if cliente.telefone:
        empresa = db.query(Empresa).filter(Empresa.id == user.empresa_id).first()
        try:
            import asyncio
            asyncio.run(enviar_mensagem_template(
                telefone_destino=cliente.telefone,
                nome_template="confirmacao_agendamento",
                idioma="pt_BR",
                parametros=[
                    cliente.nome,
                    empresa.nome if empresa else "",
                    a.inicio.strftime("%d/%m/%Y"),
                    a.inicio.strftime("%H:%M"),
                ],
            ))
        except Exception as e:
            logger.error(f"Falha ao enviar confirmação WhatsApp para agendamento {a.id}: {e}")

    return enrich(a, db)

@router.get("/", response_model=list[AgendamentoOut])
def listar_agendamentos(data: date = None, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    query = db.query(Agendamento).filter(Agendamento.empresa_id == user.empresa_id, Agendamento.ativo.is_(True))
    if data:
        query = query.filter(Agendamento.inicio.cast(Date) == data)
    agendamentos = query.order_by(Agendamento.inicio.asc()).all()
    return [enrich(a, db) for a in agendamentos]

@router.get("/{agendamento_id}", response_model=AgendamentoOut)
def buscar_agendamento(agendamento_id: int, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    a = db.query(Agendamento).filter(Agendamento.id == agendamento_id, Agendamento.empresa_id == user.empresa_id, Agendamento.ativo.is_(True)).first()
    if not a:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado")
    return enrich(a, db)

@router.put("/{agendamento_id}/", response_model=AgendamentoOut)
def atualizar_agendamento(agendamento_id: int, payload: AgendamentoUpdate, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    a = db.query(Agendamento).filter(Agendamento.id == agendamento_id, Agendamento.empresa_id == user.empresa_id, Agendamento.ativo.is_(True)).first()
    if not a:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado")

    novo_inicio = payload.inicio if payload.inicio else a.inicio
    novo_fim = payload.fim if payload.fim else a.fim
    novo_func = payload.funcionario_id if payload.funcionario_id else a.funcionario_id

    if verificar_conflito(db, user.empresa_id, novo_func, novo_inicio, novo_fim, excluir_id=agendamento_id):
        raise HTTPException(status_code=409, detail="Conflito de horário — este funcionário já tem agendamento neste período")

    for campo, valor in payload.model_dump(exclude_unset=True).items():
        setattr(a, campo, valor)
    db.commit(); db.refresh(a)
    return enrich(a, db)

@router.delete("/{agendamento_id}/")
def deletar_agendamento(agendamento_id: int, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    a = db.query(Agendamento).filter(Agendamento.id == agendamento_id, Agendamento.empresa_id == user.empresa_id, Agendamento.ativo.is_(True)).first()
    if not a:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado")
    a.ativo = False; db.commit()
    return {"mensagem": "Agendamento removido com sucesso"}

@router.patch("/{agendamento_id}/cancelar", response_model=AgendamentoOut)
def cancelar_agendamento(agendamento_id: int, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    a = db.query(Agendamento).filter(Agendamento.id == agendamento_id, Agendamento.empresa_id == user.empresa_id, Agendamento.ativo.is_(True)).first()
    if not a:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado")
    if a.status == "cancelado":
        raise HTTPException(status_code=400, detail="Agendamento já está cancelado")
    a.status = "cancelado"; db.commit(); db.refresh(a)
    return enrich(a, db)
