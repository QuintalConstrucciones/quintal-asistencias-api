from pydantic import BaseModel
from typing import Optional
from datetime import time

class TurnoResponse(BaseModel):
    turno_id: int
    nombre: str
    hora_entrada: Optional[time] = None
    hora_salida: Optional[time] = None
    cruza_medianoche: int
    activo: int
    asignados: int = 0

    class Config:
        from_attributes = True

class TurnoListResponse(BaseModel):
    total: int
    data: list[TurnoResponse]