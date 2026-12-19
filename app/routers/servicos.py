from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.deps import get_db, get_current_user
from app.models import Usuario, Servico
from app.schemas import ServicoCreate, ServicoUpdate, ServicoOut

router = APIRouter(prefix="/servicos", tags=["servicos"])


@router.post("/", response_model=ServicoOut)
def criar_servico(
    payload: ServicoCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    servico = Servico(
        empresa_id=user.empresa_id,
        nome=payload.nome,
        duracao_min=payload.duracao_min,
        preco=payload.preco,
    )
    db.add(servico)
    db.commit()
    db.refresh(servico)
    return servico


@router.get("/", response_model=list[ServicoOut])
def listar_servicos(
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return (
        db.query(Servico)
        .filter(
            Servico.empresa_id == user.empresa_id,
            Servico.ativo.is_(True),
        )
        .order_by(Servico.nome.asc())
        .all()
    )


@router.get("/{servico_id}", response_model=ServicoOut)
def buscar_servico(
    servico_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    servico = (
        db.query(Servico)
        .filter(
            Servico.id == servico_id,
            Servico.empresa_id == user.empresa_id,
            Servico.ativo.is_(True),
        )
        .first()
    )
    if not servico:
        raise HTTPException(status_code=404, detail="Serviço não encontrado")
    return servico


@router.put("/{servico_id}", response_model=ServicoOut)
def atualizar_servico(
    servico_id: int,
    payload: ServicoUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    servico = (
        db.query(Servico)
        .filter(
            Servico.id == servico_id,
            Servico.empresa_id == user.empresa_id,
            Servico.ativo.is_(True),
        )
        .first()
    )
    if not servico:
        raise HTTPException(status_code=404, detail="Serviço não encontrado")

    for campo, valor in payload.model_dump(exclude_unset=True).items():
        setattr(servico, campo, valor)

    db.commit()
    db.refresh(servico)
    return servico


@router.delete("/{servico_id}")
def deletar_servico(
    servico_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    servico = (
        db.query(Servico)
        .filter(
            Servico.id == servico_id,
            Servico.empresa_id == user.empresa_id,
            Servico.ativo.is_(True),
        )
        .first()
    )
    if not servico:
        raise HTTPException(status_code=404, detail="Serviço não encontrado")

    servico.ativo = False
    db.commit()
    return {"mensagem": "Serviço removido com sucesso"}