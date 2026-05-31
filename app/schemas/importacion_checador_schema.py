from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class ImportacionChecadorResponse(BaseModel):
    importacion_checador_id: int
    fecha_importacion: datetime
    nombre_archivo: str
    importado_por: int
    registros_procesados: int
    duplicados_descartados: int
    no_registrados: int
    tiempo_proceso: float
    created_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True
