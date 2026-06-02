from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class NoRegistradoItem(BaseModel):
    numero_empleado_raw: str
    nombre_raw: Optional[str] = None


class RegistroRawItem(BaseModel):
    numero_empleado_raw: str
    nombre_raw: Optional[str] = None
    evento: str  # IN | OUT
    fecha_hora: datetime
    resultado: str  # procesado | duplicado | empleado_no_encontrado


class ImportacionResponse(BaseModel):
    importacion_id: int
    procesados: int
    duplicados_descartados: int
    no_registrados: int
    tiempo_proceso: float
    no_registrados_detalle: list[NoRegistradoItem]
    registros: list[RegistroRawItem]


class ImportacionHistorialItem(BaseModel):
    importacion_id: int
    fecha_importacion: datetime
    ruta: str
    importado_por: str
    registros_procesados: int
    duplicados_descartados: int
    no_registrados: int
    tiempo_proceso: float

    class Config:
        from_attributes = True


class ImportacionHistorialResponse(BaseModel):
    total: int
    data: list[ImportacionHistorialItem]
