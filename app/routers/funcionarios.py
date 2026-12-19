from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.deps import get_db, get_current_user
from app.models import Usuario, Funcionario
from app.schemas import FuncionarioCreate, FuncionarioUpdate, FuncionarioOut

router = APIRouter(prefix="/funcionarios", tags=["funcionarios"])


@router.post("/", response_model=FuncionarioOut)
def criar_funcionario(
    payload: FuncionarioCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    funcionario = Funcionario(
        empresa_id=user.empresa_id,
        nome=payload.nome,
        telefone=payload.telefone,
        especialidade=payload.especialidade,
    )
    db.add(funcionario)
    db.commit()
    db.refresh(funcionario)
    return funcionario


@router.get("/", response_model=list[FuncionarioOut])
def listar_funcionarios(
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return (
        db.query(Funcionario)
        .filter(
            Funcionario.empresa_id == user.empresa_id,
            Funcionario.ativo.is_(True),
        )
        .order_by(Funcionario.nome.asc())
        .all()
    )


@router.get("/{funcionario_id}", response_model=FuncionarioOut)
def buscar_funcionario(
    funcionario_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    funcionario = (
        db.query(Funcionario)
        .filter(
            Funcionario.id == funcionario_id,
            Funcionario.empresa_id == user.empresa_id,
            Funcionario.ativo.is_(True),
        )
        .first()
    )
    if not funcionario:
        raise HTTPException(status_code=404, detail="Funcionário não encontrado")
    return funcionario


@router.put("/{funcionario_id}", response_model=FuncionarioOut)
def atualizar_funcionario(
    funcionario_id: int,
    payload: FuncionarioUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    funcionario = (
        db.query(Funcionario)
        .filter(
            Funcionario.id == funcionario_id,
            Funcionario.empresa_id == user.empresa_id,
            Funcionario.ativo.is_(True),
        )
        .first()
    )
    if not funcionario:
        raise HTTPException(status_code=404, detail="Funcionário não encontrado")

    for campo, valor in payload.model_dump(exclude_unset=True).items():
        setattr(funcionario, campo, valor)

    db.commit()
    db.refresh(funcionario)
    return funcionario


@router.delete("/{funcionario_id}")
def deletar_funcionario(
    funcionario_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    funcionario = (
        db.query(Funcionario)
        .filter(
            Funcionario.id == funcionario_id,
            Funcionario.empresa_id == user.empresa_id,
            Funcionario.ativo.is_(True),
        )
        .first()
    )
    if not funcionario:
        raise HTTPException(status_code=404, detail="Funcionário não encontrado")

    funcionario.ativo = False
    db.commit()
    return {"mensagem": "Funcionário removido com sucesso"}
