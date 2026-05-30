# app/schemas/categoria_schema.py
from pydantic import BaseModel
from typing import Optional

class CategoriaResponse(BaseModel):
    categoria_id: int
    nombre: str
    descripcion: Optional[str]
    activo: int
    trabajadores: int = 0

    class Config:
        from_attributes = True

class CategoriaListResponse(BaseModel):
    total: int
    data: list[CategoriaResponse]
    
class CategoriaCreate(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    
class CategoriaUpdate(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
