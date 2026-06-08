# Esquemas Pydantic para trabajador (Creación, Edición, Respuesta)
from pydantic import BaseModel, Field
from typing import List, Optional

class TrabajadorAsistenciaItem(BaseModel):
    fecha: str = Field(..., description="Fecha de la asistencia (YYYY-MM-DD)")
    entrada_real: Optional[str] = Field(None, description="Hora de entrada real (HH:MM)")
    salida_real: Optional[str] = Field(None, description="Hora de salida real (HH:MM)")
    estado: str = Field(..., description="Estado de la asistencia (ej. puntual, falta, etc.)")
    tuvo_retardo: int = Field(..., description="Indica si tuvo retardo (0 o 1)")
    salio_antes: int = Field(..., description="Indica si salió antes de tiempo (0 o 1)")

    class Config:
        from_attributes = True

class TrabajadorAsistenciaHistorialResponse(BaseModel):
    total: int = Field(..., description="Total de registros de asistencia")
    data: List[TrabajadorAsistenciaItem] = Field(..., description="Listado de asistencias de la página actual")
