from pydantic import BaseModel
from typing import List, Optional
from datetime import date

class AsistenciaDiariaItem(BaseModel):
    id_empleado: int
    numero_empleado: str
    nombre: str
    categoria: str
    horario: Optional[str] = None
    entrada_real: Optional[str] = None
    salida_real: Optional[str] = None
    estado: str
    tuvo_retardo: int
    salio_antes: int

    class Config:
        from_attributes = True

class AsistenciaDiariaResponse(BaseModel):
    fecha: str
    total: int
    page: int
    per_page: int
    data: List[AsistenciaDiariaItem]
