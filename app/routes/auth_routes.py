from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.auth_schema import LoginRequest, TokenResponse, PerfilResponse, CambiarPasswordRequest
from app.modules.auth.service import AuthService
from app.models.usuario_sistema_model import UsuarioSistema

router = APIRouter(prefix="/auth", tags=["Autenticación"])

@router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    return AuthService.authenticate_user(db, credentials)

@router.get("/me", response_model=PerfilResponse)
def get_me(current_user: UsuarioSistema = Depends(get_current_user)):
    return AuthService.get_me(current_user)

@router.put("/me/password", status_code=204)
def cambiar_password(
    request: CambiarPasswordRequest,
    db: Session = Depends(get_db),
    current_user: UsuarioSistema = Depends(get_current_user),
):
    AuthService.cambiar_password(db, current_user, request)
