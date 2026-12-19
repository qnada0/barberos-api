from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.deps import get_db
from app.deps import get_current_user
from app.models import Usuario, Cliente
from app.schemas import ClienteCreate, ClienteUpdate, ClienteOut


router = APIRouter(prefix="/clientes", tags=["clientes"])


@router.post("/", response_model=ClienteOut)
def criar_cliente(
    payload: ClienteCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    cliente = Cliente(
        empresa_id=user.empresa_id,
        nome=payload.nome,
        telefone=payload.telefone,
        email=payload.email,
        observacao=payload.observacao,
    )

    db.add(cliente)
    db.commit()
    db.refresh(cliente)

    return cliente


@router.get("/", response_model=list[ClienteOut])
def listar_clientes(
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return (
        db.query(Cliente)
        .filter(
            Cliente.empresa_id == user.empresa_id,
            Cliente.ativo.is_(True),
        )
        .order_by(Cliente.id.desc())
        .all()
    )


@router.get("/{cliente_id}", response_model=ClienteOut)
def buscar_cliente(
    cliente_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    cliente = (
        db.query(Cliente)
        .filter(
            Cliente.id == cliente_id,
            Cliente.empresa_id == user.empresa_id,
            Cliente.ativo.is_(True),
        )
        .first()
    )

    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    return cliente


@router.put("/{cliente_id}", response_model=ClienteOut)
def atualizar_cliente(
    cliente_id: int,
    payload: ClienteUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    cliente = (
        db.query(Cliente)
        .filter(
            Cliente.id == cliente_id,
            Cliente.empresa_id == user.empresa_id,
            Cliente.ativo.is_(True),
        )
        .first()
    )

    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    dados = payload.model_dump(exclude_unset=True)

    for campo, valor in dados.items():
        setattr(cliente, campo, valor)

    db.commit()
    db.refresh(cliente)

    return cliente


@router.delete("/{cliente_id}")
def deletar_cliente(
    cliente_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    cliente = (
        db.query(Cliente)
        .filter(
            Cliente.id == cliente_id,
            Cliente.empresa_id == user.empresa_id,
            Cliente.ativo.is_(True),
        )
        .first()
    )

    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    cliente.ativo = False

    db.commit()

    return {"mensagem": "Cliente removido com sucesso"}
