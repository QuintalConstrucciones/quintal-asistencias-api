from pydantic import BaseModel, EmailStr
from typing import Optional

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    usuario_sistema_id: int
    nombre: str
    email: str
    rol: str
    activo: int

    class Config:
        from_attributes = True

class UsuarioToken(BaseModel):
    id: int
    nombre: str
    email: str
    rol: str

class TokenResponse(BaseModel):
    token: str
    expiration: str
    usuario: UsuarioToken

class PerfilResponse(BaseModel):
    id: int
    nombre: str
    email: str
    rol: str

class CambiarPasswordRequest(BaseModel):
    password_actual: str
    nueva_password: str
    confirmar_password: str