from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date

class AsistenciaDiariaItem(BaseModel):
    asistencia_id: int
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
    actividad: Optional[str] = None

    class Config:
        from_attributes = True

class AsistenciaDiariaResponse(BaseModel):
    fecha: str
    total: int
    page: int
    per_page: int
    data: List[AsistenciaDiariaItem]


class ActividadInput(BaseModel):
    descripcion: str = Field(
        ..., min_length=1, max_length=255,
        description="Descripción de la actividad realizada durante la jornada"
    )


class ActividadResponse(BaseModel):
    asistencia_id: int
    actividad: Optional[str] = None

    class Config:
        from_attributes = True
