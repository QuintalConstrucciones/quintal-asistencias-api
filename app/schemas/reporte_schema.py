from pydantic import BaseModel
from typing import List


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
