from fastapi import APIRouter, Depends, HTTPException, Request
import secrets
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
from sqlalchemy.orm import Session
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from typing import Optional
from pydantic import BaseModel

from app.deps import get_db
from app.models import Empresa, Funcionario, Servico, Agendamento, Cliente

router = APIRouter(prefix="/publico", tags=["publico"])

@router.get("/{slug}")
@limiter.limit("30/minute")
def get_barbearia(request: Request, slug: str, db: Session = Depends(get_db)):
    empresa = db.query(Empresa).filter(Empresa.slug == slug, Empresa.ativo.is_(True)).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Barbearia não encontrada")
    return {
        "id": empresa.id,
        "nome": empresa.nome,
        "slug": empresa.slug,
        "telefone": empresa.telefone,
        "endereco": empresa.endereco,
        "descricao": empresa.descricao,
        "horario_abertura": empresa.horario_abertura or "08:00",
        "horario_fechamento": empresa.horario_fechamento or "18:00",
        "logo_url": empresa.logo_url,
    }

@router.get("/{slug}/servicos")
@limiter.limit("30/minute")
def get_servicos(request: Request, slug: str, db: Session = Depends(get_db)):
    empresa = db.query(Empresa).filter(Empresa.slug == slug).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Barbearia não encontrada")
    servicos = db.query(Servico).filter(Servico.empresa_id == empresa.id, Servico.ativo.is_(True)).all()
    return [{"id":s.id,"nome":s.nome,"duracao_min":s.duracao_min,"preco":float(s.preco) if s.preco else None} for s in servicos]

@router.get("/{slug}/funcionarios")
@limiter.limit("30/minute")
def get_funcionarios(request: Request, slug: str, db: Session = Depends(get_db)):
    empresa = db.query(Empresa).filter(Empresa.slug == slug).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Barbearia não encontrada")
    funcionarios = db.query(Funcionario).filter(Funcionario.empresa_id == empresa.id, Funcionario.ativo.is_(True)).all()
    return [{"id":f.id,"nome":f.nome,"especialidade":f.especialidade} for f in funcionarios]

@router.get("/{slug}/horarios")
@limiter.limit("60/minute")
def get_horarios(request: Request, slug: str, data: str, servico_id: int, funcionario_id: Optional[int] = None, db: Session = Depends(get_db)):
    empresa = db.query(Empresa).filter(Empresa.slug == slug).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Barbearia não encontrada")
    
    servico = db.query(Servico).filter(Servico.id == servico_id, Servico.empresa_id == empresa.id).first()
    if not servico:
        raise HTTPException(status_code=404, detail="Serviço não encontrado")

    duracao = servico.duracao_min
    dia = date.fromisoformat(data)
    horarios = []
    inicio_dia = datetime(dia.year, dia.month, dia.day, 8, 0)
    fim_dia    = datetime(dia.year, dia.month, dia.day, 18, 0)
    slot = inicio_dia

    # Agendamentos existentes no dia
    from sqlalchemy import Date
    ags = db.query(Agendamento).filter(
        Agendamento.empresa_id == empresa.id,
        Agendamento.ativo.is_(True),
        Agendamento.status.notin_(["cancelado"]),
        Agendamento.inicio.cast(Date) == dia,
    )
    if funcionario_id:
        ags = ags.filter(Agendamento.funcionario_id == funcionario_id)
    ags = ags.all()

    while slot + timedelta(minutes=duracao) <= fim_dia:
        fim_slot = slot + timedelta(minutes=duracao)
        ocupado = any(
            a.inicio.replace(tzinfo=None) < fim_slot and a.fim.replace(tzinfo=None) > slot
            for a in ags
        )
        horarios.append({"hora": slot.strftime("%H:%M"), "disponivel": not ocupado})
        slot += timedelta(minutes=30)

    return horarios

class AgendamentoPublicoIn(BaseModel):
    nome: str
    telefone: str
    servico_id: int
    funcionario_id: Optional[int] = None
    data: str
    hora: str

@router.post("/{slug}/agendar")
@limiter.limit("5/minute")
def agendar(request: Request, slug: str, payload: AgendamentoPublicoIn, db: Session = Depends(get_db)):
    empresa = db.query(Empresa).filter(Empresa.slug == slug).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Barbearia não encontrada")

    servico = db.query(Servico).filter(Servico.id == payload.servico_id, Servico.empresa_id == empresa.id).first()
    if not servico:
        raise HTTPException(status_code=404, detail="Serviço não encontrado")

    # Busca ou cria cliente pelo telefone
    cliente = db.query(Cliente).filter(Cliente.telefone == payload.telefone, Cliente.empresa_id == empresa.id).first()
    if not cliente:
        cliente = Cliente(nome=payload.nome, telefone=payload.telefone, empresa_id=empresa.id, ativo=True)
        db.add(cliente)
        db.commit()
        db.refresh(cliente)

    inicio = datetime.fromisoformat(f"{payload.data}T{payload.hora}:00").replace(tzinfo=ZoneInfo("America/Sao_Paulo"))
    fim    = inicio + timedelta(minutes=servico.duracao_min)

    # Verifica conflito de horário
    if payload.funcionario_id:
        conflito = db.query(Agendamento).filter(
            Agendamento.empresa_id == empresa.id,
            Agendamento.funcionario_id == payload.funcionario_id,
            Agendamento.ativo.is_(True),
            Agendamento.status.notin_(["cancelado"]),
            Agendamento.inicio < fim,
            Agendamento.fim > inicio,
        ).first()
        if conflito:
            raise HTTPException(status_code=409, detail="Horário não disponível. Escolha outro horário.")

    token = secrets.token_urlsafe(32)
    ag = Agendamento(
        empresa_id=empresa.id,
        cliente_id=cliente.id,
        funcionario_id=payload.funcionario_id,
        servico_id=payload.servico_id,
        inicio=inicio,
        fim=fim,
        status="confirmado",
        origem="site",
        token_cancelamento=token,
        ativo=True,
        preco=servico.preco,
    )
    db.add(ag)
    db.commit()
    db.refresh(ag)

    return {
        "mensagem": "Agendamento confirmado!",
        "token_cancelamento": ag.token_cancelamento,
        "id": ag.id,
        "cliente": cliente.nome,
        "servico": servico.nome,
        "data": payload.data,
        "hora": payload.hora,
    }

@router.get("/cancelar/{token}")
def ver_cancelamento(token: str, db: Session = Depends(get_db)):
    ag = db.query(Agendamento).filter(
        Agendamento.token_cancelamento == token,
        Agendamento.ativo.is_(True),
    ).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado")
    
    cliente = db.query(Cliente).filter(Cliente.id == ag.cliente_id).first()
    servico = db.query(Servico).filter(Servico.id == ag.servico_id).first() if ag.servico_id else None
    
    return {
        "id": ag.id,
        "status": ag.status,
        "inicio": ag.inicio.isoformat(),
        "cliente_nome": cliente.nome if cliente else None,
        "servico_nome": servico.nome if servico else ag.servico,
        "pode_cancelar": ag.status not in ["cancelado", "concluido"],
    }

@router.post("/cancelar/{token}")
def cancelar_pelo_cliente(token: str, db: Session = Depends(get_db)):
    ag = db.query(Agendamento).filter(
        Agendamento.token_cancelamento == token,
        Agendamento.ativo.is_(True),
    ).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado")
    if ag.status in ["cancelado", "concluido"]:
        raise HTTPException(status_code=400, detail="Este agendamento não pode ser cancelado")
    
    ag.status = "cancelado"
    db.commit()
    return {"mensagem": "Agendamento cancelado com sucesso"}
