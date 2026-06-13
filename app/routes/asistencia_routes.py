from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import date
from typing import Optional

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.asistencia_schema import (
    AsistenciaDiariaResponse,
    ActividadInput,
    ActividadResponse,
)
from app.modules.asistencia.service import AsistenciaService

router = APIRouter(prefix="/asistencia", tags=["Asistencias"])

@router.get("/diaria", response_model=AsistenciaDiariaResponse)
def get_asistencia_diaria(
    fecha: Optional[date] = Query(None, description="Fecha de consulta (YYYY-MM-DD)"),
    estado: str = Query("todos", description="Filtrar por estado (todos, puntual, falta, etc.)"),
    categoria: str = Query("todas", description="Filtrar por categoría (todas, ID, o nombre)"),
    buscar: str = Query("", description="Buscar por nombre, apellidos o número de empleado"),
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(100, ge=1, le=100, description="Registros por página"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Obtiene las asistencias diarias de los trabajadores con paginación y filtros por:
    - Fecha específica
    - Estado de asistencia
    - Categoría (todas, por ID, o nombre de categoría)
    - Búsqueda (nombre, apellido paterno/materno, o número de empleado)
    """
    return AsistenciaService.get_asistencia_diaria(
        db=db,
        fecha_consulta=fecha,
        page=page,
        per_page=per_page,
        estado=estado,
        categoria=categoria,
        buscar=buscar
    )


@router.put("/{asistencia_id}/actividad", response_model=ActividadResponse)
def guardar_actividad(
    asistencia_id: int,
    data: ActividadInput,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Registra o actualiza la actividad realizada en una asistencia (RF-42, RF-43).
    """
    return AsistenciaService.guardar_actividad(
        db=db,
        asistencia_id=asistencia_id,
        descripcion=data.descripcion
    )


@router.delete("/{asistencia_id}/actividad", response_model=ActividadResponse)
def eliminar_actividad(
    asistencia_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Elimina la actividad registrada en una asistencia (RF-44).
    """
    return AsistenciaService.eliminar_actividad(db=db, asistencia_id=asistencia_id)
