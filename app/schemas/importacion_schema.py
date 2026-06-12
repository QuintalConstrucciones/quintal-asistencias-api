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
    asistencia_estado: Optional[str] = None   # puntual | retardo | falta | incompleta
    tuvo_retardo: Optional[int] = None


class ImportacionResponse(BaseModel):
    importacion_id: int
    procesados: int
    duplicados_descartados: int
    no_registrados: int
    tiempo_proceso: float
    no_registrados_detalle: list[NoRegistradoItem]
    registros: list[RegistroRawItem]


class IgnorarNoRegistradoRequest(BaseModel):
    numero_empleado_raw: str


class IgnorarNoRegistradoResponse(BaseModel):
    numero_empleado_raw: str
    checadas_ignoradas: int
    no_registrados_restantes: int


class ImportacionHistorialItem(BaseModel):
    id: int
    fecha_importacion: str
    ruta: str
    importado_por: str
    registros_procesados: int
    errores: int
    estado: str

    class Config:
        from_attributes = True


class ImportacionHistorialResponse(BaseModel):
    total: int
    page: int
    per_page: int
    data: list[ImportacionHistorialItem]
