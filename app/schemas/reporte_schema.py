from pydantic import BaseModel, Field
from typing import List, Optional

class DailyReportItem(BaseModel):
    trabajador_id: int = Field(..., description="ID del trabajador")
    numero_empleado: str = Field(..., description="Número de empleado")
    nombre: str = Field(..., description="Nombre completo del trabajador")
    categoria: str = Field(..., description="Nombre de la categoría del trabajador")
    entrada_real: Optional[str] = Field(None, description="Hora de entrada real (HH:MM) o None")
    salida_real: Optional[str] = Field(None, description="Hora de salida real (HH:MM) o None")
    estado: str = Field(..., description="Estado de la asistencia (puntual, falta, etc.)")
    tuvo_retardo: int = Field(..., description="Indica si tuvo retardo (0 o 1)")
    salio_antes: int = Field(..., description="Indica si salió antes de su horario (0 o 1)")

    class Config:
        from_attributes = True

class DailyReportResponse(BaseModel):
    total: int = Field(..., description="Total de registros")
    page: int = Field(..., description="Página actual")
    data: List[DailyReportItem] = Field(..., description="Listado de reportes de asistencia diaria")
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
