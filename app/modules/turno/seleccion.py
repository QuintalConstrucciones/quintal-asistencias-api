# Selección de turno por día — fuente única de verdad.
#
# Antes existían tres implementaciones independientes (asistencia diaria,
# reporte semanal e importación) que podían divergir. Esta función centraliza
# la regla para que todas coincidan.
from datetime import date


def dia_semana_sistema(fecha: date) -> int:
    """Día de la semana en el formato de turno_dia_semana:
    0=Domingo, 1=Lunes, ..., 6=Sábado."""
    return (fecha.weekday() + 1) % 7


def seleccionar_tds_para_fecha(tds_list, fecha: date):
    """
    Devuelve el TurnoDiaSemana aplicable a una fecha (o None).

    Prioridad:
      1. Excepción del día  → es_default=0 y dia_semana coincide con la fecha.
      2. Default general    → es_default=1.

    fecha_inicio / fecha_fin acotan la vigencia del registro (None = sin límite).
    """
    dia = dia_semana_sistema(fecha)
    excepcion = None
    default = None
    for tds in tds_list:
        if tds.fecha_inicio and tds.fecha_inicio > fecha:
            continue
        if tds.fecha_fin and tds.fecha_fin < fecha:
            continue
        if tds.es_default == 0 and tds.dia_semana == dia:
            excepcion = tds
        elif tds.es_default == 1:
            default = tds
    return excepcion or default
