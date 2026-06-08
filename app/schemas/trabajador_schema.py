# Esquemas Pydantic para trabajador (Creación, Edición, Respuesta)
from pydantic import BaseModel, Field
from typing import List, Optional

# ── Listar trabajadores ──────────────────────────────────────────────────────

class TrabajadorListItem(BaseModel):
    trabajador_id: int = Field(..., description="ID del trabajador")
    numero_empleado: str = Field(..., description="Número de empleado")
    nombre: str = Field(..., description="Nombre completo del trabajador")
    curp: Optional[str] = Field(None, description="CURP del trabajador")
    nss: Optional[str] = Field(None, description="Número de Seguridad Social")
    categoria: str = Field(..., description="Nombre de la categoría")
    turno_nombre: Optional[str] = Field(None, description="Nombre del turno asignado")
    turno_horario: Optional[str] = Field(None, description="Horario del turno (HH:MM - HH:MM)")
    activo: int = Field(..., description="Estado del trabajador (1=activo, 0=inactivo)")

    class Config:
        from_attributes = True

class TrabajadorListResponse(BaseModel):
    total: int = Field(..., description="Total de registros filtrados")
    page: int = Field(..., description="Página actual")
    per_page: int = Field(..., description="Registros por página")
    data: List[TrabajadorListItem] = Field(..., description="Listado de trabajadores")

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

class TrabajadorIncidenciaItem(BaseModel):
    folio: str = Field(..., description="Folio único de la incidencia")
    tipo: str = Field(..., description="Tipo de la incidencia")
    fecha: str = Field(..., description="Fecha de la incidencia / asistencia relacionada (YYYY-MM-DD)")
    observaciones: Optional[str] = Field(None, description="Observaciones de la incidencia")

    class Config:
        from_attributes = True

class TrabajadorIncidenciasResponse(BaseModel):
    total: int = Field(..., description="Total de incidencias del trabajador")
    data: List[TrabajadorIncidenciaItem] = Field(..., description="Listado de incidencias de la página actual")

class TrabajadorBajaResponse(BaseModel):
    numero_empleado: str = Field(..., description="Número de empleado del trabajador dado de baja")
    nombre_completo: str = Field(..., description="Nombre completo del trabajador dado de baja")

    class Config:
        from_attributes = True
