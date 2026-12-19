from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import Date
from datetime import date, timedelta
from decimal import Decimal
from collections import Counter

from app.deps import get_db, get_current_user
from app.models import Usuario, Agendamento, Cliente, Servico

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

def calcular_receita(agendamentos):
    total = Decimal("0")
    for a in agendamentos:
        if a.status == "concluido" and a.preco:
            total += a.preco
    return float(total)

@router.get("/")
def get_dashboard(db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    hoje = date.today()
    empresa_id = user.empresa_id

    ags_hoje = db.query(Agendamento).filter(
        Agendamento.empresa_id == empresa_id,
        Agendamento.ativo.is_(True),
        Agendamento.inicio.cast(Date) == hoje,
    ).all()

    receita_semanal = []
    for i in range(6, -1, -1):
        dia = hoje - timedelta(days=i)
        ags_dia = db.query(Agendamento).filter(
            Agendamento.empresa_id == empresa_id,
            Agendamento.ativo.is_(True),
            Agendamento.status == "concluido",
            Agendamento.inicio.cast(Date) == dia,
        ).all()
        receita_semanal.append({
            "dia": dia.strftime("%a").capitalize(),
            "data": dia.isoformat(),
            "v": calcular_receita(ags_dia),
        })

    sete_dias = hoje - timedelta(days=7)
    clientes_novos = db.query(Cliente).filter(
        Cliente.empresa_id == empresa_id,
        Cliente.ativo.is_(True),
        Cliente.criado_em.cast(Date) >= sete_dias,
    ).count()

    total_clientes = db.query(Cliente).filter(
        Cliente.empresa_id == empresa_id,
        Cliente.ativo.is_(True),
    ).count()

    return {
        "hoje": {
            "total": len(ags_hoje),
            "confirmados": len([a for a in ags_hoje if a.status == "confirmado"]),
            "concluidos": len([a for a in ags_hoje if a.status == "concluido"]),
            "cancelados": len([a for a in ags_hoje if a.status == "cancelado"]),
            "pendentes": len([a for a in ags_hoje if a.status == "pendente"]),
            "receita": calcular_receita(ags_hoje),
        },
        "clientes": {
            "novos_7dias": clientes_novos,
            "total": total_clientes,
        },
        "receita_semanal": receita_semanal,
        "total_semana": sum(d["v"] for d in receita_semanal),
    }

@router.get("/relatorio/")
def get_relatorio(
    inicio: date = Query(...),
    fim: date = Query(...),
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    empresa_id = user.empresa_id

    ags = db.query(Agendamento).filter(
        Agendamento.empresa_id == empresa_id,
        Agendamento.ativo.is_(True),
        Agendamento.inicio.cast(Date) >= inicio,
        Agendamento.inicio.cast(Date) <= fim,
    ).all()

    delta = (fim - inicio).days + 1
    por_dia = []
    for i in range(delta):
        dia = inicio + timedelta(days=i)
        ags_dia = [a for a in ags if a.inicio.date() == dia]
        ags_concluidos = [a for a in ags_dia if a.status == "concluido"]
        por_dia.append({
            "data": dia.isoformat(),
            "dia": dia.strftime("%d/%m"),
            "v": calcular_receita(ags_concluidos),
            "agendamentos": len(ags_dia),
        })

    servicos_count = Counter()
    for a in ags:
        if a.servico_id:
            s = db.query(Servico).filter(Servico.id == a.servico_id).first()
            if s:
                servicos_count[s.nome] += 1
        elif a.servico:
            servicos_count[a.servico] += 1

    clientes_novos = db.query(Cliente).filter(
        Cliente.empresa_id == empresa_id,
        Cliente.ativo.is_(True),
        Cliente.criado_em.cast(Date) >= inicio,
        Cliente.criado_em.cast(Date) <= fim,
    ).count()

    return {
        "periodo": {"inicio": inicio.isoformat(), "fim": fim.isoformat()},
        "resumo": {
            "total": len(ags),
            "concluidos": len([a for a in ags if a.status == "concluido"]),
            "cancelados": len([a for a in ags if a.status == "cancelado"]),
            "confirmados": len([a for a in ags if a.status == "confirmado"]),
            "pendentes": len([a for a in ags if a.status == "pendente"]),
            "receita": calcular_receita([a for a in ags if a.status == "concluido"]),
            "clientes_novos": clientes_novos,
        },
        "por_dia": por_dia,
        "top_servicos": [{"nome": k, "total": v} for k, v in servicos_count.most_common(5)],
    }
