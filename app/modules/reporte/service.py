# Lógica de negocio para el módulo de reportes
from datetime import date
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.modules.reporte.repository import (
    ReporteRepository,
    rango_dias,
    dia_semana_idx,
    ETIQUETAS_DIA,
    INCIDENCIA_BADGE,
    INCIDENCIA_LABEL,
)
from app.schemas.reporte_schema import (
    ReporteSemanalResponse,
    ReporteSemanalItem,
    DiaColumna,
    ReporteDiarioItem,
    ReporteDiarioResponse,
)

DIAS_TRABAJADOS_BADGES = {'A', 'R', 'S', 'IC'}


def _nombre_completo(t) -> str:
    partes = [t.nombre]
    if t.apellido_paterno:
        partes.append(t.apellido_paterno)
    if t.apellido_materno:
        partes.append(t.apellido_materno)
    return " ".join(partes).strip()


def _incidencia_tipo(asistencia) -> str | None:
    for inc in (asistencia.incidencias or []):
        if inc.deleted_at is None:
            return inc.tipo
    return None


def _detalle_dia(asistencia, turno, fecha: date, fecha_ingreso) -> dict:
    """Calcula badge, horas y texto de estado para un día de un trabajador."""
    # Día de descanso (turno sin hora de entrada)
    if turno is not None and turno.hora_entrada is None:
        return {'badge': 'D', 'entrada': None, 'salida': None, 'estado_texto': 'Descanso'}

    # Antes de su fecha de ingreso: no aplica
    if fecha_ingreso and fecha < fecha_ingreso:
        return {'badge': '', 'entrada': None, 'salida': None, 'estado_texto': ''}

    if asistencia is not None:
        entrada = asistencia.entrada_real.strftime('%H:%M') if asistencia.entrada_real else None
        salida = asistencia.salida_real.strftime('%H:%M') if asistencia.salida_real else None
        tipo = _incidencia_tipo(asistencia)
        if tipo == 'permiso_sin_goce':
            if asistencia.estado == 'falta':
                underlying = 'F'
            elif asistencia.tuvo_retardo == 1:
                underlying = 'R'
            elif asistencia.salio_antes == 1:
                underlying = 'S'
            elif asistencia.estado == 'incompleta':
                underlying = 'IC'
            else:
                underlying = 'A'
            return {
                'badge': 'PS',
                'underlying_badge': underlying,
                'entrada': entrada, 'salida': salida,
                'estado_texto': INCIDENCIA_LABEL.get('permiso_sin_goce', 'Permiso sin goce'),
            }
        if tipo:
            return {
                'badge': INCIDENCIA_BADGE.get(tipo, 'J'),
                'entrada': entrada, 'salida': salida,
                'estado_texto': INCIDENCIA_LABEL.get(tipo, tipo),
            }
        if asistencia.estado == 'falta':
            return {'badge': 'F', 'entrada': None, 'salida': None, 'estado_texto': 'Falta'}
        if asistencia.tuvo_retardo == 1:
            return {'badge': 'R', 'entrada': entrada, 'salida': salida, 'estado_texto': ''}
        if asistencia.salio_antes == 1:
            return {'badge': 'S', 'entrada': entrada, 'salida': salida, 'estado_texto': ''}
        if asistencia.estado == 'incompleta':
            return {'badge': 'IC', 'entrada': entrada, 'salida': salida, 'estado_texto': ''}
        return {'badge': 'A', 'entrada': entrada, 'salida': salida, 'estado_texto': ''}

    # Sin registro de asistencia
    if fecha_ingreso and fecha == fecha_ingreso:
        # RN-05: el primer día de ingreso no cuenta como falta
        return {'badge': '', 'entrada': None, 'salida': None, 'estado_texto': ''}
    return {'badge': 'F', 'entrada': None, 'salida': None, 'estado_texto': 'Falta'}


class ReporteService:

    @staticmethod
    def _validar_rango(inicio: date, fin: date) -> None:
        if fin < inicio:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La fecha de fin no puede ser anterior a la fecha de inicio."
            )
        if (fin - inicio).days > 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El reporte semanal sólo permite seleccionar máximo una semana (7 días)."
            )

    @staticmethod
    def computar_semanal(db: Session, inicio: date, fin: date) -> tuple[list[date], list[dict]]:
        """
        Devuelve (dias, reportes) donde reportes es una lista de dicts por trabajador
        con detalle por día y totales. Usado tanto por la API como por los exports.
        """
        ReporteService._validar_rango(inicio, fin)

        dias = rango_dias(inicio, fin)
        trabajadores = ReporteRepository.cargar_trabajadores(db)
        turnos_dict, tds_por_trab = ReporteRepository.cargar_config_turnos(db)
        asistencias = ReporteRepository.cargar_asistencias(db, inicio, fin)

        reportes = []
        for t in trabajadores:
            tds_list = tds_por_trab.get(t.trabajador_id, [])
            detalle_dias = []
            dias_trabajados = retardos = faltas = salidas_antes = tiempo_min = 0

            for fecha in dias:
                turno = ReporteRepository.turno_para_dia(tds_list, turnos_dict, fecha)
                asistencia = asistencias.get((t.trabajador_id, fecha))
                d = _detalle_dia(asistencia, turno, fecha, t.fecha_ingreso)
                d['fecha'] = fecha
                detalle_dias.append(d)

                badge_count = d.get('underlying_badge', d['badge'])
                if badge_count in DIAS_TRABAJADOS_BADGES:
                    dias_trabajados += 1
                if badge_count == 'R':
                    retardos += 1
                if badge_count == 'F':
                    faltas += 1
                if badge_count == 'S':
                    salidas_antes += 1
                if asistencia and asistencia.entrada_real and asistencia.salida_real:
                    delta = (asistencia.salida_real - asistencia.entrada_real).total_seconds() / 60
                    if delta > 0:
                        tiempo_min += int(delta)

            faltas += retardos // 3

            reportes.append({
                'numero_empleado': t.numero_empleado,
                'nombre': _nombre_completo(t),
                'categoria': t.categoria.nombre if t.categoria else 'Sin categoría',
                'dias': detalle_dias,
                'dias_trabajados': dias_trabajados,
                'retardos': retardos,
                'faltas': faltas,
                'salidas_antes': salidas_antes,
                'tiempo_total_min': tiempo_min,
            })

        return dias, reportes

    @staticmethod
    def computar_diario(db: Session, fecha: date, categoria: str = "todas") -> list[dict]:
        """
        Calcula el reporte de un día para TODOS los trabajadores activos:
        - Presentes: usan los datos reales de su asistencia.
        - Ausentes en día laboral: se marcan como 'falta'.
        - Día de descanso (turno sin hora de entrada): se marcan como 'descanso'.
        - Antes de su ingreso o en su primer día sin checada (RN-05): no se listan.
        Ordenado numéricamente por número de empleado.
        """
        trabajadores = ReporteRepository.cargar_trabajadores(db)
        turnos_dict, tds_por_trab = ReporteRepository.cargar_config_turnos(db)
        asistencias = ReporteRepository.cargar_asistencias(db, fecha, fecha)

        cat = (categoria or "todas").strip().lower()
        rows = []
        for t in trabajadores:
            if cat != "todas":
                if cat.isdigit():
                    if t.categoria_id != int(cat):
                        continue
                elif not t.categoria or t.categoria.nombre.lower() != cat:
                    continue

            turno = ReporteRepository.turno_para_dia(
                tds_por_trab.get(t.trabajador_id, []), turnos_dict, fecha
            )
            asistencia = asistencias.get((t.trabajador_id, fecha))

            horario = None
            if turno and turno.hora_entrada and turno.hora_salida:
                horario = f"{turno.hora_entrada.strftime('%H:%M')} - {turno.hora_salida.strftime('%H:%M')}"

            if asistencia is not None:
                entrada = asistencia.entrada_real.strftime('%H:%M') if asistencia.entrada_real else None
                salida = asistencia.salida_real.strftime('%H:%M') if asistencia.salida_real else None
                estado = asistencia.estado
                tuvo_retardo = asistencia.tuvo_retardo
                salio_antes = asistencia.salio_antes
                actividad = asistencia.actividad
            else:
                if turno is not None and turno.hora_entrada is None:
                    estado = 'descanso'
                elif t.fecha_ingreso and fecha < t.fecha_ingreso:
                    continue   # aún no era empleado
                elif t.fecha_ingreso and fecha == t.fecha_ingreso:
                    continue   # RN-05: el primer día no cuenta como falta
                else:
                    estado = 'falta'
                entrada = salida = actividad = None
                tuvo_retardo = salio_antes = 0

            rows.append({
                'numero_empleado': t.numero_empleado,
                'nombre': _nombre_completo(t),
                'categoria': t.categoria.nombre if t.categoria else 'Sin categoría',
                'horario': horario,
                'entrada': entrada,
                'salida': salida,
                'estado': estado,
                'tuvo_retardo': tuvo_retardo,
                'salio_antes': salio_antes,
                'actividad': actividad,
            })

        rows.sort(key=lambda r: (len(r['numero_empleado']), r['numero_empleado']))
        return rows

    @staticmethod
    def obtener_diario(
        db: Session, fecha: date, categoria: str, page: int, per_page: int
    ) -> ReporteDiarioResponse:
        rows = ReporteService.computar_diario(db, fecha, categoria)
        total = len(rows)
        inicio = (page - 1) * per_page
        data = [
            ReporteDiarioItem(
                numero_empleado=r['numero_empleado'],
                nombre=r['nombre'],
                categoria=r['categoria'],
                horario=r['horario'],
                entrada_real=r['entrada'],
                salida_real=r['salida'],
                estado=r['estado'],
                tuvo_retardo=r['tuvo_retardo'],
                salio_antes=r['salio_antes'],
                actividad=r['actividad'],
            )
            for r in rows[inicio:inicio + per_page]
        ]
        return ReporteDiarioResponse(fecha=fecha.strftime('%Y-%m-%d'), total=total, data=data)

    @staticmethod
    def obtener_semanal(db: Session, inicio: date, fin: date) -> ReporteSemanalResponse:
        dias, reportes = ReporteService.computar_semanal(db, inicio, fin)

        columnas = [
            DiaColumna(fecha=f.strftime('%Y-%m-%d'), etiqueta=ETIQUETAS_DIA[dia_semana_idx(f)])
            for f in dias
        ]
        data = [
            ReporteSemanalItem(
                numero_empleado=r['numero_empleado'],
                nombre=r['nombre'],
                categoria=r['categoria'],
                badges=[d['badge'] for d in r['dias']],
                dias_trabajados=r['dias_trabajados'],
                retardos=r['retardos'],
                faltas=r['faltas'],
            )
            for r in reportes
        ]
        return ReporteSemanalResponse(
            fecha_inicio=inicio.strftime('%Y-%m-%d'),
            fecha_fin=fin.strftime('%Y-%m-%d'),
            dias=columnas,
            total=len(data),
            data=data,
        )
