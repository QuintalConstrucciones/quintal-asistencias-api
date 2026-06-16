from io import BytesIO
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.reporte_schema import ReporteSemanalResponse, ReporteDiarioResponse
from app.modules.reporte.service import ReporteService
from app.modules.reporte import pdf as reporte_pdf
from app.modules.reporte import excel as reporte_excel

router = APIRouter(prefix="/reportes", tags=["Reportes"])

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


def _estado_label(estado: str, tuvo_retardo: int, salio_antes: int) -> str:
    if estado == 'falta':
        return 'Falta'
    if estado == 'descanso':
        return 'Descanso'
    if tuvo_retardo:
        return 'Retardo'
    if salio_antes:
        return 'Salió antes'
    if estado == 'puntual':
        return 'Puntual'
    if estado == 'incompleta':
        return 'Incompleta'
    return estado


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


@router.get("/diario", response_model=ReporteDiarioResponse)
def reporte_diario(
    fecha: Optional[date] = Query(None, description="Fecha del reporte (YYYY-MM-DD)"),
    categoria: str = Query("todas", description="Filtrar por categoría (todas, ID o nombre)"),
    page: int = Query(1, ge=1),
    per_page: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Reporte de asistencia del día para TODOS los trabajadores activos: los ausentes
    en día laboral se muestran como falta y los días de descanso como tal.
    """
    return ReporteService.obtener_diario(db, fecha or date.today(), categoria, page, per_page)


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
    f = fecha or date.today()
    fecha_str = f.strftime('%Y-%m-%d')
    rows = ReporteService.computar_diario(db, f, categoria)
    base = f"reporte_dia_{fecha_str}"
    filas = [
        [r['numero_empleado'], r['nombre'], r['categoria'],
         r['entrada'] or '—', r['salida'] or '—',
         _estado_label(r['estado'], r['tuvo_retardo'], r['salio_antes'])]
        for r in rows
    ]

    if formato == "excel":
        contenido = reporte_excel.excel_diario(fecha_str, filas)
        return _archivo(contenido, f"{base}.xlsx", MEDIA_XLSX)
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
    f = fecha or date.today()
    fecha_str = f.strftime('%Y-%m-%d')
    rows = ReporteService.computar_diario(db, f, categoria)
    base = f"reporte_actividades_{fecha_str}"
    filas = [
        [r['numero_empleado'], r['nombre'], r['categoria'],
         r['entrada'] or '—', r['salida'] or '—',
         r['actividad'] or 'Sin actividad registrada']
        for r in rows
    ]

    if formato == "excel":
        contenido = reporte_excel.excel_actividades(fecha_str, filas)
        return _archivo(contenido, f"{base}.xlsx", MEDIA_XLSX)
    contenido = reporte_pdf.pdf_actividades(fecha_str, filas)
    return _archivo(contenido, f"{base}.pdf", MEDIA_PDF)
