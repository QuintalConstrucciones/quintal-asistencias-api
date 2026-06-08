# Rutas / Endpoints de FastAPI para trabajador
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.trabajador_schema import TrabajadorAsistenciaHistorialResponse, TrabajadorIncidenciasResponse
from app.modules.trabajador.service import TrabajadorService

router = APIRouter(prefix="/trabajadores", tags=["Trabajadores"])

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
