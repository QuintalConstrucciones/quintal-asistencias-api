# Acceso a datos / cómputo para el módulo de reportes
from datetime import date, timedelta
from typing import Optional
from sqlalchemy.orm import Session, joinedload

from app.models.trabajador_model import Trabajador
from app.models.asistencia_model import Asistencia
from app.models.categoria_model import Categoria
from app.models.turno_dia_semana_model import TurnoDiaSemana
from app.models.turno_model import Turno


ETIQUETAS_DIA = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb']

INCIDENCIA_BADGE = {
    'permiso_sin_goce': 'PS',
    'incapacidad_imss': 'I',
    'accidente_trabajo': 'AT',
    'justificada': 'J',
}

INCIDENCIA_LABEL = {
    'permiso_sin_goce': 'Permiso sin goce',
    'incapacidad_imss': 'Incapacidad IMSS',
    'accidente_trabajo': 'Accidente trabajo',
    'justificada': 'Justificada',
}


def dia_semana_idx(fecha: date) -> int:
    """0=Domingo, 1=Lunes, ..., 6=Sábado (consistente con turno_dia_semana)."""
    return (fecha.weekday() + 1) % 7


def rango_dias(inicio: date, fin: date) -> list[date]:
    dias = []
    actual = inicio
    while actual <= fin:
        dias.append(actual)
        actual += timedelta(days=1)
    return dias


class ReporteRepository:

    @staticmethod
    def cargar_trabajadores(db: Session) -> list[Trabajador]:
        return (
            db.query(Trabajador)
            .options(joinedload(Trabajador.categoria))
            .filter(Trabajador.activo == 1, Trabajador.deleted_at.is_(None))
            .order_by(Trabajador.numero_empleado.asc())
            .all()
        )

    @staticmethod
    def cargar_config_turnos(db: Session) -> tuple[dict, dict]:
        turnos = db.query(Turno).all()
        turnos_dict = {t.turno_id: t for t in turnos}

        tds_all = (
            db.query(TurnoDiaSemana)
            .filter(TurnoDiaSemana.deleted_at.is_(None))
            .all()
        )
        tds_por_trabajador: dict[int, list] = {}
        for tds in tds_all:
            tds_por_trabajador.setdefault(tds.trabajador_id, []).append(tds)
        return turnos_dict, tds_por_trabajador

    @staticmethod
    def cargar_asistencias(db: Session, inicio: date, fin: date) -> dict:
        """{(trabajador_id, fecha): Asistencia} con incidencias precargadas."""
        asistencias = (
            db.query(Asistencia)
            .options(joinedload(Asistencia.incidencias))
            .filter(
                Asistencia.fecha >= inicio,
                Asistencia.fecha <= fin,
                Asistencia.deleted_at.is_(None),
            )
            .all()
        )
        return {(a.trabajador_id, a.fecha): a for a in asistencias}

    @staticmethod
    def turno_para_dia(tds_list: list, turnos_dict: dict, fecha: date) -> Optional[Turno]:
        """Turno aplicable a un día: prioridad excepción del día > default general."""
        dia = dia_semana_idx(fecha)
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
        elegido = excepcion or default
        return turnos_dict.get(elegido.turno_id) if elegido else None
