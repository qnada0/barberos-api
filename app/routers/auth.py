from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from jose import jwt, JWTError
from sqlalchemy.orm import Session

from app.deps import get_db, get_current_user
from app.models import Usuario, Empresa
from app.schemas import (
    LoginInput, TokenPairOut, RefreshTokenInput,
    MeOut, RegisterInput, RegisterOut
)
from app.security import (
    create_access_token, create_refresh_token,
    verify_password, get_password_hash,
    SECRET_KEY, ALGORITHM
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _build_token_payload(user: Usuario) -> dict:
    """Monta o payload padrão do token."""
    return {
        "sub": str(user.id),
        "empresa_id": user.empresa_id,
        "perfil": user.perfil,
    }


@router.post("/register", response_model=RegisterOut)
def register(payload: RegisterInput, db: Session = Depends(get_db)):
    existing_user = db.query(Usuario).filter(Usuario.email == payload.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Usuário já existe")

    empresa = Empresa(
        nome=payload.nome_empresa,
        email=payload.email,
        plano_ativo=True,
        ativo=True,
    )
    db.add(empresa)
    db.commit()
    db.refresh(empresa)

    new_user = Usuario(
        email=payload.email,
        senha_hash=get_password_hash(str(payload.senha).strip()),
        nome=payload.nome,
        perfil="admin",
        empresa_id=empresa.id,
        ativo=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return RegisterOut(
        msg="Empresa e usuário criados com sucesso",
        empresa_id=empresa.id,
        usuario_id=new_user.id,
    )


@router.post("/login", response_model=TokenPairOut)
def login(payload: LoginInput, db: Session = Depends(get_db)):
    user = db.query(Usuario).filter(Usuario.email == payload.email).first()

    if not user or not user.ativo:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciais inválidas")

    if not verify_password(str(payload.senha).strip(), user.senha_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciais inválidas")

    user.ultimo_login_em = datetime.now(timezone.utc)
    db.commit()

    token_payload = _build_token_payload(user)

    return TokenPairOut(
        access_token=create_access_token(token_payload),
        refresh_token=create_refresh_token(token_payload),
    )


@router.post("/refresh", response_model=TokenPairOut)
def refresh(payload: RefreshTokenInput, db: Session = Depends(get_db)):
    try:
        data = jwt.decode(payload.refresh_token, SECRET_KEY, algorithms=[ALGORITHM])

        if data.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Token inválido")

        user_id = int(data.get("sub"))
        empresa_id = int(data.get("empresa_id"))

    except (JWTError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Refresh token inválido ou expirado")

    user = db.query(Usuario).filter(
        Usuario.id == user_id,
        Usuario.empresa_id == empresa_id,
        Usuario.ativo.is_(True),
    ).first()

    if not user:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")

    token_payload = _build_token_payload(user)

    return TokenPairOut(
        access_token=create_access_token(token_payload),
        refresh_token=create_refresh_token(token_payload),
    )


@router.get("/me", response_model=MeOut)
def me(current_user: Usuario = Depends(get_current_user)):
    return current_user