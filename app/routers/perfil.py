import re
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel, field_validator
from app.deps import get_db, get_current_user
from app.models import Usuario, Empresa

router = APIRouter(prefix="/perfil", tags=["perfil"])

SLUG_REGEX = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class PerfilUpdate(BaseModel):
    nome: Optional[str] = None
    telefone: Optional[str] = None
    endereco: Optional[str] = None
    descricao: Optional[str] = None
    horario_abertura: Optional[str] = None
    horario_fechamento: Optional[str] = None
    logo_url: Optional[str] = None
    formas_pagamento: Optional[str] = None
    slug: Optional[str] = None

    @field_validator("slug")
    @classmethod
    def validar_slug(cls, v):
        if v is None:
            return v
        v = v.strip().lower()
        if not SLUG_REGEX.match(v):
            raise ValueError(
                "Slug inválido. Use apenas letras minúsculas, números e hífens (ex: minha-barbearia)"
            )
        return v


class WhatsappConfigUpdate(BaseModel):
    whatsapp_phone_number_id: str


def serializar_empresa(empresa: Empresa) -> dict:
    return {
        "id": empresa.id,
        "nome": empresa.nome,
        "email": empresa.email,
        "slug": empresa.slug,
        "telefone": empresa.telefone,
        "endereco": empresa.endereco,
        "descricao": empresa.descricao,
        "horario_abertura": empresa.horario_abertura or "08:00",
        "horario_fechamento": empresa.horario_fechamento or "18:00",
        "logo_url": empresa.logo_url,
        "formas_pagamento": empresa.formas_pagamento,
        "whatsapp_conectado": bool(empresa.whatsapp_phone_number_id),
    }


@router.get("/")
def get_perfil(db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    empresa = db.query(Empresa).filter(Empresa.id == user.empresa_id).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa nao encontrada")
    return serializar_empresa(empresa)


@router.put("/")
def update_perfil(payload: PerfilUpdate, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    empresa = db.query(Empresa).filter(Empresa.id == user.empresa_id).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa nao encontrada")

    dados = payload.model_dump(exclude_unset=True)

    if "slug" in dados and dados["slug"]:
        conflito = (
            db.query(Empresa)
            .filter(Empresa.slug == dados["slug"], Empresa.id != empresa.id)
            .first()
        )
        if conflito:
            raise HTTPException(status_code=409, detail="Este slug já está em uso por outra empresa")

    for campo, valor in dados.items():
        setattr(empresa, campo, valor)

    db.commit()
    db.refresh(empresa)
    return serializar_empresa(empresa)


@router.put("/whatsapp")
def update_whatsapp_config(
    payload: WhatsappConfigUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Vincula o phone_number_id da Meta a esta empresa. Restrito a administradores."""
    if getattr(user, "perfil", None) != "admin":
        raise HTTPException(status_code=403, detail="Apenas administradores podem configurar o WhatsApp")

    empresa = db.query(Empresa).filter(Empresa.id == user.empresa_id).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa nao encontrada")

    conflito = (
        db.query(Empresa)
        .filter(
            Empresa.whatsapp_phone_number_id == payload.whatsapp_phone_number_id,
            Empresa.id != empresa.id,
        )
        .first()
    )
    if conflito:
        raise HTTPException(
            status_code=409,
            detail="Este número de WhatsApp já está vinculado a outra empresa",
        )

    empresa.whatsapp_phone_number_id = payload.whatsapp_phone_number_id
    db.commit()
    db.refresh(empresa)
    return serializar_empresa(empresa)
