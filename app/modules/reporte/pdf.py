# Generación de PDFs de reportes (reportlab)
from io import BytesIO
from datetime import date

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, HRFlowable
)

EMPRESA = "QUINTAL CONSTRUCCIONES"
DEPARTAMENTO = "OBRA"
QUINTAL = colors.HexColor("#c2703e")

DIAS_NOMBRE = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
MESES_NOMBRE = [
    'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
    'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'
]

DISCLAIMER = (
    "Al firmar este documento el empleado declara estar conforme con la información "
    "en él presentada y no se reserva reclamación posterior alguna."
)


def _fecha_larga(d: date) -> str:
    return f"{DIAS_NOMBRE[d.weekday()]} {d.day} {MESES_NOMBRE[d.month - 1]} {d.year}"


def _fmt_horas(total_min: int) -> str:
    h = total_min // 60
    m = total_min % 60
    return f"{h}:{m:02d} [{round(total_min / 60, 2):.2f}]"


def _styles():
    base = getSampleStyleSheet()
    return {
        'titulo': ParagraphStyle('titulo', parent=base['Title'], fontSize=13, spaceAfter=6),
        'h2': ParagraphStyle('h2', parent=base['Heading2'], fontSize=11, textColor=QUINTAL),
        'normal': base['Normal'],
        'right': ParagraphStyle('right', parent=base['Normal'], alignment=TA_RIGHT, fontSize=8, textColor=colors.grey),
        'center': ParagraphStyle('center', parent=base['Normal'], alignment=TA_CENTER, fontSize=8),
        'small': ParagraphStyle('small', parent=base['Normal'], fontSize=8),
        'worker': ParagraphStyle('worker', parent=base['Heading1'], fontSize=12, alignment=TA_CENTER),
    }


# ──────────────────────────────────────────────────────────────────────────
# Reporte semanal — una hoja por trabajador (formato tipo nómina)
# ──────────────────────────────────────────────────────────────────────────
def pdf_semanal(dias, reportes, inicio: date, fin: date) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=letter,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm, leftMargin=1.8 * cm, rightMargin=1.8 * cm
    )
    s = _styles()
    periodo = f"{_fecha_larga(inicio)} - {_fecha_larga(fin)}"
    elementos = []

    if not reportes:
        elementos.append(Paragraph("Sin trabajadores para el período seleccionado.", s['normal']))

    for idx, r in enumerate(reportes):
        # Encabezado empresa / período
        elementos.append(Paragraph(EMPRESA, s['h2']))
        elementos.append(Paragraph(periodo, s['right']))
        elementos.append(Spacer(1, 4))
        elementos.append(Paragraph(f"{r['numero_empleado']}. {r['nombre'].upper()}", s['worker']))
        elementos.append(Spacer(1, 2))
        elementos.append(Paragraph(
            f"<b>Departamento:</b> {DEPARTAMENTO} &nbsp;&nbsp;&nbsp; "
            f"<b>Puesto:</b> {r['categoria']} &nbsp;&nbsp;&nbsp; <b>Subdepartamento:</b>",
            s['small']
        ))
        elementos.append(Spacer(1, 6))

        # Tabla de días
        filas = [['Fecha', 'Entrada', 'Salida']]
        for d in r['dias']:
            if d['entrada']:
                entrada, salida = d['entrada'], (d['salida'] or '—')
            else:
                entrada, salida = '', (d['estado_texto'] or '')
            filas.append([_fecha_larga(d['fecha']), entrada, salida])

        tabla = Table(filas, colWidths=[9 * cm, 3.5 * cm, 3.5 * cm])
        tabla.setStyle(TableStyle([
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elementos.append(tabla)
        elementos.append(Spacer(1, 10))

        # Totales
        elementos.append(Paragraph(
            f"<b>Tiempo total laborado:</b> {_fmt_horas(r['tiempo_total_min'])} &nbsp;&nbsp;&nbsp; "
            f"<b>Días trabajados:</b> {r['dias_trabajados']}",
            s['normal']
        ))
        elementos.append(Spacer(1, 4))
        totales = [[
            f"Faltas: {r['faltas']}",
            f"Retardos: {r['retardos']}",
            f"Salidas antes: {r['salidas_antes']}",
        ]]
        t_tot = Table(totales, colWidths=[6 * cm, 5 * cm, 5 * cm])
        t_tot.setStyle(TableStyle([('FONTSIZE', (0, 0), (-1, -1), 9)]))
        elementos.append(t_tot)
        elementos.append(Spacer(1, 30))

        # Firma
        elementos.append(HRFlowable(width=7 * cm, thickness=0.7, color=colors.black, hAlign='CENTER'))
        elementos.append(Paragraph("Firma del empleado", s['center']))
        elementos.append(Spacer(1, 6))
        elementos.append(Paragraph(DISCLAIMER, s['center']))

        if idx < len(reportes) - 1:
            elementos.append(PageBreak())

    doc.build(elementos)
    return buf.getvalue()


# ──────────────────────────────────────────────────────────────────────────
# Reportes tabulares (día y actividades)
# ──────────────────────────────────────────────────────────────────────────
def _pdf_tabla(titulo: str, subtitulo: str, encabezados: list[str], filas: list[list[str]],
               anchos: list[float]) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=letter,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm, leftMargin=1.5 * cm, rightMargin=1.5 * cm
    )
    s = _styles()
    elementos = [
        Paragraph(EMPRESA, s['h2']),
        Paragraph(titulo, s['titulo']),
        Paragraph(subtitulo, s['small']),
        Spacer(1, 10),
    ]

    data = [encabezados] + (filas if filas else [['Sin registros'] + [''] * (len(encabezados) - 1)])
    tabla = Table(data, colWidths=anchos, repeatRows=1)
    tabla.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f3efe9")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#555555")),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor("#dddddd")),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elementos.append(tabla)
    doc.build(elementos)
    return buf.getvalue()


def pdf_diario(fecha: str, filas: list[list[str]]) -> bytes:
    return _pdf_tabla(
        "Reporte del día",
        f"Asistencia del {fecha}",
        ['Núm.', 'Trabajador', 'Categoría', 'Entrada', 'Salida', 'Estado'],
        filas,
        [2 * cm, 6 * cm, 3 * cm, 2.2 * cm, 2.2 * cm, 2.6 * cm],
    )


def pdf_actividades(fecha: str, filas: list[list[str]]) -> bytes:
    return _pdf_tabla(
        "Reporte de actividades",
        f"Actividades del {fecha}",
        ['Núm.', 'Trabajador', 'Categoría', 'Entrada', 'Salida', 'Actividad'],
        filas,
        [1.8 * cm, 5 * cm, 2.6 * cm, 2 * cm, 2 * cm, 5.6 * cm],
    )
