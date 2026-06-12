# Esquemas Pydantic para trabajador (Creación, Edición, Respuesta)
from datetime import date
from pydantic import BaseModel, Field, field_validator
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

# ── Detalle de un trabajador ─────────────────────────────────────────────────

class TrabajadorDetalleTurnoDefault(BaseModel):
    turno_id: int
    nombre: str
    hora_entrada: str
    hora_salida: str

class TrabajadorDetalleExcepcion(BaseModel):
    dia_semana: int
    turno_id: int
    turno_nombre: str
    hora_entrada: Optional[str] = None
    hora_salida: Optional[str] = None

class TrabajadorDetalleResponse(BaseModel):
    trabajador_id: int
    numero_empleado: str
    nombre: str
    apellido_paterno: str
    apellido_materno: Optional[str] = None
    curp: Optional[str] = None
    nss: Optional[str] = None
    fecha_nacimiento: Optional[str] = None
    fecha_ingreso: Optional[str] = None
    categoria_id: int
    categoria: str
    activo: int
    turno_default: Optional[TrabajadorDetalleTurnoDefault] = None
    excepciones: List[TrabajadorDetalleExcepcion] = []

    class Config:
        from_attributes = True

# ── Crear trabajador ─────────────────────────────────────────────────────────

class TrabajadorExcepcionInput(BaseModel):
    """Turno de excepción por día de la semana (es_default=0)."""
    dia_semana: int = Field(
        ..., ge=0, le=6,
        description="Día de la semana: 0=Domingo, 1=Lunes, 2=Martes, 3=Miércoles, 4=Jueves, 5=Viernes, 6=Sábado"
    )
    turno_id: int = Field(..., description="ID del turno asignado para ese día")

class TrabajadorCreateInput(BaseModel):
    numero_empleado: str = Field(..., description="Número de empleado único (debe coincidir con el ID del TIMEWORK A6W)")
    nombre: str = Field(..., max_length=100, description="Nombre(s) del trabajador")
    apellido_paterno: str = Field(..., max_length=100, description="Apellido paterno")
    apellido_materno: Optional[str] = Field(None, max_length=100, description="Apellido materno")
    curp: Optional[str] = Field(None, min_length=18, max_length=18, description="CURP (18 caracteres)")
    nss: Optional[str] = Field(None, min_length=11, max_length=11, description="NSS (11 dígitos numéricos)")
    fecha_nacimiento: Optional[date] = Field(None, description="Fecha de nacimiento (YYYY-MM-DD)")
    fecha_ingreso: Optional[date] = Field(None, description="Fecha de ingreso (YYYY-MM-DD)")
    categoria_id: int = Field(..., description="ID de la categoría del trabajador")
    turno_default_id: int = Field(..., description="ID del turno general por defecto")
    excepciones: Optional[List[TrabajadorExcepcionInput]] = Field(
        default=[], description="Lista de excepciones de turno por día de la semana"
    )

    @field_validator("nss")
    @classmethod
    def nss_solo_digitos(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.isdigit():
            raise ValueError("El NSS debe contener únicamente dígitos")
        return v

class TrabajadorCreateResponse(BaseModel):
    numero_empleado: str = Field(..., description="Número de empleado del trabajador creado")
    nombre_completo: str = Field(..., description="Nombre completo del trabajador creado")

# ── Editar trabajador ────────────────────────────────────────────────────────

class TrabajadorUpdateInput(TrabajadorCreateInput):
    """
    Datos para actualizar un trabajador (RF-25). Mismos campos que el alta.
    Las excepciones enviadas reemplazan por completo las existentes.
    """
    pass

class TrabajadorUpdateResponse(BaseModel):
    numero_empleado: str = Field(..., description="Número de empleado del trabajador actualizado")
    nombre_completo: str = Field(..., description="Nombre completo del trabajador actualizado")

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
