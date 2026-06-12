from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from datetime import date
from typing import Optional

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.usuario_sistema_model import UsuarioSistema
from app.schemas.reporte_schema import DailyReportResponse
from io import BytesIO
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.reporte_schema import ReporteSemanalResponse
from app.modules.reporte.service import ReporteService
from app.modules.reporte import pdf as reporte_pdf
from app.modules.reporte import excel as reporte_excel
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
MEDIA_PDF = "application/pdf"
MEDIA_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _semana_actual() -> tuple[date, date]:
    hoy = date.today()
    lunes = hoy - timedelta(days=hoy.weekday())
    return lunes, lunes + timedelta(days=3)  # lunes a jueves


def _archivo(contenido: bytes, nombre: str, media: str) -> StreamingResponse:
    return StreamingResponse(
        BytesIO(contenido),
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


def _estado_label(item) -> str:
    if item.estado == 'falta':
        return 'Falta'
    if item.tuvo_retardo:
        return 'Retardo'
    if item.salio_antes:
        return 'Salió antes'
    if item.estado == 'puntual':
        return 'Puntual'
    if item.estado == 'incompleta':
        return 'Incompleta'
    return item.estado


def _filas_diario(db: Session, fecha: Optional[date], categoria: str) -> tuple[str, list]:
    fecha = fecha or date.today()
    resp = AsistenciaService.get_asistencia_diaria(
        db=db, fecha_consulta=fecha, page=1, per_page=10000,
        estado='todos', categoria=categoria, buscar=''
    )
    fecha_str = resp.fecha
    return fecha_str, resp.data


# ──────────────────────────────────────────────────────────────────────────
# Reporte semanal (datos)
# ──────────────────────────────────────────────────────────────────────────
@router.get("/semanal", response_model=ReporteSemanalResponse)
def reporte_semanal(
    fecha_inicio: Optional[date] = Query(None, description="Lunes de la semana (YYYY-MM-DD)"),
    fecha_fin: Optional[date] = Query(None, description="Fin de la semana (máx. 7 días después del inicio)"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Reporte semanal de asistencia con indicador por día (A, R, F, PS, I, AT, J, IC, S, D)
    y totales de días trabajados, retardos y faltas. Sólo permite un rango de máximo una semana.
    """
    if not fecha_inicio or not fecha_fin:
        ini, fin = _semana_actual()
        fecha_inicio = fecha_inicio or ini
        fecha_fin = fecha_fin or fin
    return ReporteService.obtener_semanal(db, fecha_inicio, fecha_fin)


# ──────────────────────────────────────────────────────────────────────────
# Exportaciones
# ──────────────────────────────────────────────────────────────────────────
@router.get("/semanal/export")
def exportar_semanal(
    formato: str = Query("pdf", pattern="^(pdf|excel)$"),
    fecha_inicio: Optional[date] = Query(None),
    fecha_fin: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not fecha_inicio or not fecha_fin:
        ini, fin = _semana_actual()
        fecha_inicio = fecha_inicio or ini
        fecha_fin = fecha_fin or fin

    dias, reportes = ReporteService.computar_semanal(db, fecha_inicio, fecha_fin)
    base = f"reporte_semanal_{fecha_inicio}_{fecha_fin}"

    if formato == "excel":
        contenido = reporte_excel.excel_semanal(dias, reportes, fecha_inicio, fecha_fin)
        return _archivo(contenido, f"{base}.xlsx", MEDIA_XLSX)
    contenido = reporte_pdf.pdf_semanal(dias, reportes, fecha_inicio, fecha_fin)
    return _archivo(contenido, f"{base}.pdf", MEDIA_PDF)


@router.get("/diario/export")
def exportar_diario(
    formato: str = Query("pdf", pattern="^(pdf|excel)$"),
    fecha: Optional[date] = Query(None),
    categoria: str = Query("todas"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    fecha_str, items = _filas_diario(db, fecha, categoria)
    base = f"reporte_dia_{fecha_str}"

    if formato == "excel":
        filas = [
            [it.numero_empleado, it.nombre, it.categoria,
             it.entrada_real or '—', it.salida_real or '—', _estado_label(it)]
            for it in items
        ]
        contenido = reporte_excel.excel_diario(fecha_str, filas)
        return _archivo(contenido, f"{base}.xlsx", MEDIA_XLSX)

    filas = [
        [it.numero_empleado, it.nombre, it.categoria,
         it.entrada_real or '—', it.salida_real or '—', _estado_label(it)]
        for it in items
    ]
    contenido = reporte_pdf.pdf_diario(fecha_str, filas)
    return _archivo(contenido, f"{base}.pdf", MEDIA_PDF)


@router.get("/actividades/export")
def exportar_actividades(
    formato: str = Query("pdf", pattern="^(pdf|excel)$"),
    fecha: Optional[date] = Query(None),
    categoria: str = Query("todas"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    fecha_str, items = _filas_diario(db, fecha, categoria)
    base = f"reporte_actividades_{fecha_str}"
    filas = [
        [it.numero_empleado, it.nombre, it.categoria,
         it.entrada_real or '—', it.salida_real or '—',
         it.actividad or 'Sin actividad registrada']
        for it in items
    ]

    if formato == "excel":
        contenido = reporte_excel.excel_actividades(fecha_str, filas)
        return _archivo(contenido, f"{base}.xlsx", MEDIA_XLSX)
    contenido = reporte_pdf.pdf_actividades(fecha_str, filas)
    return _archivo(contenido, f"{base}.pdf", MEDIA_PDF)
