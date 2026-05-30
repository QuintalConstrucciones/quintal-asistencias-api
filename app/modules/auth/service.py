from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.modules.auth.repository import AuthRepository
from app.core.security import verify_password, create_access_token
from app.schemas.auth_schema import LoginRequest, TokenResponse

class AuthService:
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
