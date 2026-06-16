from pydantic import BaseModel
from typing import List, Optional


class DiaColumna(BaseModel):
    fecha: str          # YYYY-MM-DD
    etiqueta: str       # Lun, Mar, Mié, ...


class ReporteSemanalItem(BaseModel):
    numero_empleado: str
    nombre: str
    categoria: str
    badges: List[str]           # alineado con la lista de días
    dias_trabajados: int
    retardos: int
    faltas: int


class ReporteSemanalResponse(BaseModel):
    fecha_inicio: str
    fecha_fin: str
    dias: List[DiaColumna]
    total: int
    data: List[ReporteSemanalItem]


class ReporteDiarioItem(BaseModel):
    numero_empleado: str
    nombre: str
    categoria: str
    horario: Optional[str] = None
    entrada_real: Optional[str] = None
    salida_real: Optional[str] = None
    estado: str          # puntual | retardo | falta | incompleta | descanso (+ flags)
    tuvo_retardo: int
    salio_antes: int
    actividad: Optional[str] = None


class ReporteDiarioResponse(BaseModel):
    fecha: str
    total: int
    data: List[ReporteDiarioItem]
