from pydantic import BaseModel, field_serializer
from typing import Optional
from datetime import time


class TurnoCreate(BaseModel):
    nombre: str
    hora_entrada: time
    hora_salida: time


class TurnoUpdate(BaseModel):
    nombre: Optional[str] = None
    hora_entrada: Optional[time] = None
    hora_salida: Optional[time] = None


class TurnoResponse(BaseModel):
    turno_id: int
    nombre: str
    hora_entrada: Optional[time] = None
    hora_salida: Optional[time] = None
    cruza_medianoche: int
    activo: int
    asignados: int = 0

    @field_serializer('hora_entrada', 'hora_salida')
    def format_time(self, t: Optional[time]) -> Optional[str]:
        return t.strftime('%H:%M') if t else None

    class Config:
        from_attributes = True


class TurnoListResponse(BaseModel):
    total: int
    data: list[TurnoResponse]