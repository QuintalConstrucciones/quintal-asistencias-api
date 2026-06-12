# Generación de Excel de reportes (openpyxl)
from io import BytesIO
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from app.modules.reporte.repository import ETIQUETAS_DIA, dia_semana_idx

HEADER_FILL = PatternFill("solid", fgColor="F3EFE9")
HEADER_FONT = Font(bold=True, color="555555")
THIN = Side(style="thin", color="DDDDDD")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _estilizar(ws, n_cols: int) -> None:
    for col in range(1, n_cols + 1):
        c = ws.cell(row=1, column=col)
        c.fill = HEADER_FILL
        c.font = HEADER_FONT
        c.alignment = Alignment(horizontal="center")
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=n_cols):
        for c in row:
            c.border = BORDER


def _to_bytes(wb: Workbook) -> bytes:
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def excel_semanal(dias, reportes, inicio: date, fin: date) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte semanal"

    etiquetas = [ETIQUETAS_DIA[dia_semana_idx(f)] for f in dias]
    encabezados = ['Núm.', 'Trabajador', 'Categoría'] + etiquetas + ['Días trab.', 'Retardos', 'Faltas']
    ws.append(encabezados)

    for r in reportes:
        ws.append([
            r['numero_empleado'], r['nombre'], r['categoria'],
            *[d['badge'] for d in r['dias']],
            r['dias_trabajados'], r['retardos'], r['faltas'],
        ])

    ws.column_dimensions['B'].width = 28
    ws.column_dimensions['C'].width = 16
    _estilizar(ws, len(encabezados))
    return _to_bytes(wb)


def excel_diario(fecha: str, filas: list[list]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte del día"
    ws.append(['Núm.', 'Trabajador', 'Categoría', 'Entrada', 'Salida', 'Estado'])
    for f in filas:
        ws.append(f)
    ws.column_dimensions['B'].width = 28
    ws.column_dimensions['C'].width = 16
    _estilizar(ws, 6)
    return _to_bytes(wb)


def excel_actividades(fecha: str, filas: list[list]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Actividades"
    ws.append(['Núm.', 'Trabajador', 'Categoría', 'Entrada', 'Salida', 'Actividad'])
    for f in filas:
        ws.append(f)
    ws.column_dimensions['B'].width = 28
    ws.column_dimensions['C'].width = 16
    ws.column_dimensions['F'].width = 32
    _estilizar(ws, 6)
    return _to_bytes(wb)
