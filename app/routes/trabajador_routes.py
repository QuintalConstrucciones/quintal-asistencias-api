# Rutas / Endpoints de FastAPI para trabajador
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.trabajador_schema import (
    TrabajadorListResponse,
    TrabajadorDetalleResponse,
    TrabajadorCreateInput,
    TrabajadorCreateResponse,
    TrabajadorUpdateInput,
    TrabajadorUpdateResponse,
    TrabajadorAsistenciaHistorialResponse,
    TrabajadorIncidenciasResponse,
    TrabajadorBajaResponse
)
from app.modules.trabajador.service import TrabajadorService

router = APIRouter(prefix="/trabajadores", tags=["Trabajadores"])

@router.get("", response_model=TrabajadorListResponse)
def listar_trabajadores(
    buscar: Optional[str] = Query(None, description="Buscar por nombre o número de empleado"),
    categoria_id: Optional[int] = Query(None, description="Filtrar por ID de categoría"),
    turno_id: Optional[int] = Query(None, description="Filtrar por ID de turno"),
    activo: Optional[int] = Query(None, description="Estado del trabajador (1=activo, 0=inactivo). Por defecto solo activos"),
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(40, ge=1, le=100, description="Registros por página"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Lista trabajadores con filtros opcionales.
    - **buscar**: filtra por nombre (nombre + apellidos) o número de empleado.
    - **categoria_id**: filtra por categoría.
    - **turno_id**: filtra por turno general asignado.
    - **activo**: 1 = activos, 0 = inactivos. Si no se envía, retorna solo activos.
    """
    return TrabajadorService.listar_trabajadores(
        db=db,
        buscar=buscar,
        categoria_id=categoria_id,
        turno_id=turno_id,
        activo=activo,
        page=page,
        per_page=per_page
    )


@router.post("", response_model=TrabajadorCreateResponse, status_code=201)
def crear_trabajador(
    payload: TrabajadorCreateInput,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Crea un nuevo trabajador junto con su turno general y excepciones de turno.
    - Genera automáticamente un registro en `turno_dia_semana` con `es_default=1` para el turno por defecto.
    - Genera un registro adicional por cada excepción enviada (`es_default=0`).
    - `numero_empleado` debe ser único y coincidir con el ID del dispositivo TIMEWORK A6W.
    """
    return TrabajadorService.crear_trabajador(db=db, payload=payload)


@router.get("/{id}", response_model=TrabajadorDetalleResponse)
def get_detalle(
    id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Obtiene el detalle completo de un trabajador: datos personales, laborales,
    turno default y excepciones por día de semana.
    """
    return TrabajadorService.get_detalle(db=db, trabajador_id=id)


@router.get("/{id}/asistencia", response_model=TrabajadorAsistenciaHistorialResponse)
def get_asistencia_historial(
    id: int,
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(10, ge=1, le=100, description="Registros por página"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Obtiene el historial de asistencias de un trabajador específico,
    ordenado de forma descendente por fecha.
    """
    return TrabajadorService.get_asistencia_historial(
        db=db,
        trabajador_id=id,
        page=page,
        per_page=per_page
    )

@router.get("/{id}/incidencias", response_model=TrabajadorIncidenciasResponse)
def get_incidencias(
    id: int,
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(10, ge=1, le=100, description="Registros por página"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Obtiene el historial de incidencias de un trabajador específico,
    ordenado de forma descendente por la fecha de asistencia relacionada.
    """
    return TrabajadorService.get_incidencias(
        db=db,
        trabajador_id=id,
        page=page,
        per_page=per_page
    )

@router.put("/{id}", response_model=TrabajadorUpdateResponse)
def actualizar_trabajador(
    id: int,
    payload: TrabajadorUpdateInput,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Actualiza los datos de un trabajador (RF-25).
    - Reemplaza por completo su turno general y excepciones por día.
    - `numero_empleado`, `CURP` y `NSS` deben seguir siendo únicos.
    - No afecta el historial previo de asistencias e incidencias.
    """
    return TrabajadorService.actualizar_trabajador(db=db, trabajador_id=id, payload=payload)


@router.delete("/{id}", response_model=TrabajadorBajaResponse)
def dar_de_baja(
    id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Realiza la baja lógica (soft delete) de un trabajador.
    """
    return TrabajadorService.dar_de_baja(db=db, trabajador_id=id)
