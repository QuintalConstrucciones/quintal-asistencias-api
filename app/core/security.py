from datetime import datetime, timedelta, timezone
from typing import Any, Union
from jose import jwt
from pwdlib import PasswordHash
from app.core.config import settings

# Inicializa pwdlib con la configuración recomendada (Argon2 / Bcrypt)
password_hash = PasswordHash.recommended()

def get_password_hash(password: str) -> str:
    """
    Genera un hash seguro para la contraseña usando pwdlib.
    """
    return password_hash.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifica la contraseña en texto plano contra el hash almacenado.
    """
    try:
        return password_hash.verify(plain_password, hashed_password)
    except Exception:
        return False

def create_access_token(subject: Union[str, Any], expires_delta: Union[timedelta, None] = None) -> tuple[str, str]:
    """
    Crea un token JWT de acceso para el usuario del sistema.
    Retorna una tupla con (token_jwt, fecha_expiracion_timestamp_string).
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    expiration_epoch = str(int(expire.timestamp()))
    return encoded_jwt, expiration_epoch
