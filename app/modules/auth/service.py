from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.modules.auth.repository import AuthRepository
from app.core.security import verify_password, create_access_token, get_password_hash
from app.schemas.auth_schema import LoginRequest, TokenResponse, PerfilResponse, CambiarPasswordRequest
from app.models.usuario_sistema_model import UsuarioSistema

class AuthService:
    @staticmethod
    def get_me(current_user: UsuarioSistema) -> PerfilResponse:
        return PerfilResponse(
            id=current_user.usuario_sistema_id,
            nombre=current_user.nombre,
            email=current_user.email,
            rol=current_user.rol,
        )

    @staticmethod
    def cambiar_password(db: Session, current_user: UsuarioSistema, request: CambiarPasswordRequest) -> None:
        if request.nueva_password != request.confirmar_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La nueva contraseña y su confirmación no coinciden",
            )
        if not verify_password(request.password_actual, current_user.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La contraseña actual es incorrecta",
            )
        hashed = get_password_hash(request.nueva_password)
        AuthRepository.update_password(db, current_user, hashed)

    @staticmethod
    def authenticate_user(db: Session, credentials: LoginRequest) -> TokenResponse:
        """
        Autentica un usuario verificando sus credenciales, estado activo y contraseña.
        Genera un token JWT si las credenciales son válidas.
        """
        # 1. Obtener usuario por correo electrónico
        user = AuthRepository.get_user_by_email(db, credentials.email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Correo electrónico o contraseña incorrectos",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # 2. Validar si el usuario está activo
        if not user.activo:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El usuario está inactivo. Contacte al administrador.",
            )

        # 3. Verificar la contraseña usando pwdlib a través del helper de seguridad
        if not verify_password(credentials.password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Correo electrónico o contraseña incorrectos",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # 4. Crear el token JWT (el 'subject' suele ser el email o el ID del usuario)
        access_token, expiration = create_access_token(subject=user.email)

        # Retorna el esquema TokenResponse
        return TokenResponse(
            token=access_token,
            expiration=expiration,
            usuario={
                "id": user.usuario_sistema_id,
                "nombre": user.nombre,
                "email": user.email,
                "rol": user.rol
            }
        )
