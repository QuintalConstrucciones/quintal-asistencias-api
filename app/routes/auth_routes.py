from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.auth_schema import LoginRequest, TokenResponse
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["Autenticación"])

@router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    """
    Endpoint para inicio de sesión de usuarios del sistema.
    Valida las credenciales (email y contraseña) y devuelve un token de acceso JWT.
    """
    return AuthService.authenticate_user(db, credentials)
