# Esquemas Pydantic para incidencia (Creación, Edición, Respuesta)
from pydantic import BaseModel, Field
from typing import Optional

class IncidenciaCreate(BaseModel):
    usuario_sistema_id: int = Field(..., description="ID del usuario del sistema")
    asistencia_id: int = Field(..., description="ID de la asistencia relacionada")
    tipo: str = Field(..., description="Tipo de incidencia (permiso_con_goce, permiso_sin_goce, incapacidad_imss, accidente_trabajo, justificada)")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones adicionales de la incidencia")

class IncidenciaResponse(BaseModel):
    folio: str = Field(..., description="Folio único secuencial asignado a la incidencia (formato INC-XXX)")

    class Config:
        from_attributes = True

class IncidenciaUpdate(BaseModel):
    trabajador_id: Optional[int] = Field(None, description="ID del trabajador (Opcional - No persistido directamente en el modelo Incidencia)")
    tipo: Optional[str] = Field(None, description="Tipo de incidencia (permiso_con_goce, permiso_sin_goce, incapacidad_imss, accidente_trabajo, justificada)")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones adicionales de la incidencia")
    asistencia_id: Optional[int] = Field(None, description="ID de la asistencia relacionada")

    class Config:
        from_attributes = True

