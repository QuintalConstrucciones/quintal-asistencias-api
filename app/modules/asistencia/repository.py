# app/modules/asistencia/repository.py
from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import date, datetime
from app.models.asistencia_model import Asistencia
from app.models.trabajador_model import Trabajador
from app.models.turno_dia_semana_model import TurnoDiaSemana
from app.models.turno_model import Turno

TURNO_DESCANSO_ID = 1  # turno "Descanso"

class AsistenciaRepository:
    @staticmethod
    def create(
        db: Session,
        trabajador_id: int,
        fecha: date,
        entrada_real: datetime | None,
        salida_real: datetime | None,
        estado: str,
        tuvo_retardo: int,
        salio_antes: int,
    ) -> Asistencia:
        asistencia = Asistencia(
            trabajador_id=trabajador_id,
            fecha=fecha,
            entrada_real=entrada_real,
            salida_real=salida_real,
            estado=estado,
            tuvo_retardo=tuvo_retardo,
            salio_antes=salio_antes,
        )
        db.add(asistencia)
        db.flush()
        db.refresh(asistencia)
        return asistencia

    @staticmethod
    def exists(db: Session, trabajador_id: int, fecha: date) -> bool:
        """True si ya existe una asistencia para ese trabajador en esa fecha."""
        stmt = (
            select(Asistencia.asistencia_id)
            .where(
                Asistencia.trabajador_id == trabajador_id,
                Asistencia.fecha == fecha,
                Asistencia.deleted_at.is_(None),
            )
            .limit(1)
        )
        return db.execute(stmt).scalar_one_or_none() is not None

    @staticmethod
    def get_trabajador_by_numero(db: Session, numero_empleado: str) -> Trabajador | None:
        stmt = (
            select(Trabajador)
            .where(
                Trabajador.numero_empleado == numero_empleado,
                Trabajador.deleted_at.is_(None),
            )
            .limit(1)
        )
        return db.execute(stmt).scalar_one_or_none()

    @staticmethod
    def get_trabajadores_activos(db: Session) -> list[Trabajador]:
        stmt = select(Trabajador).where(
            Trabajador.activo == 1,
            Trabajador.deleted_at.is_(None),
        )
        return list(db.execute(stmt).scalars().all())

    @staticmethod
    def resolver_turno(db: Session, trabajador_id: int, fecha: date) -> Turno | None:
        """Resuelve el turno del trabajador para esa fecha según prioridad:
        excepción del día > default del día > default general (dia_semana NULL).
        """
        dia = (fecha.weekday() + 1) % 7  # Python lun=0..dom=6  ->  dom=0..sab=6
        stmt = (
            select(TurnoDiaSemana, Turno)
            .join(Turno, TurnoDiaSemana.turno_id == Turno.turno_id)
            .where(
                TurnoDiaSemana.trabajador_id == trabajador_id,
                TurnoDiaSemana.deleted_at.is_(None),
            )
        )
        mejor: Turno | None = None
        mejor_prio = 0
        for tds, turno in db.execute(stmt).all():
            if tds.dia_semana == dia:
                prio = 4 if tds.es_default == 0 else 3
            elif tds.dia_semana is None:
                prio = 2 if tds.es_default == 0 else 1
            else:
                prio = 0
            if prio > mejor_prio:
                mejor_prio = prio
                mejor = turno
        return mejor