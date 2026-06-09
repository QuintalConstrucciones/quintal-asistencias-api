from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from datetime import date
from typing import Optional

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.usuario_sistema_model import UsuarioSistema
from app.schemas.reporte_schema import DailyReportResponse
from app.modules.asistencia.service import AsistenciaService

router = APIRouter(prefix="/reportes", tags=["Reportes"])

@router.get("/asistencia-diaria", response_model=DailyReportResponse, status_code=status.HTTP_200_OK)
def get_reporte_asistencia_diaria(
    fecha: Optional[date] = Query(None, description="Fecha de consulta (YYYY-MM-DD)"),
    categoria_id: Optional[int] = Query(None, description="Filtrar por ID de categoría"),
    page: int = Query(1, ge=1, description="Número de página para la paginación"),
    db: Session = Depends(get_db),
    current_user: UsuarioSistema = Depends(get_current_user)
):
    """
    Obtiene el reporte de asistencias diarias de todos los trabajadores para una fecha determinada.
    Realiza un LEFT JOIN con asistencia para incluir trabajadores sin checada con estado = falta.
    """
    return AsistenciaService.get_reporte_asistencia_diaria(
        db=db,
        fecha_consulta=fecha,
        categoria_id=categoria_id,
        page=page
    )
