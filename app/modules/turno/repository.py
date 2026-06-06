from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.turno_model import Turno
from app.models.turno_dia_semana_model import TurnoDiaSemana


class TurnoRepository:
    @staticmethod
    def get_all(db: Session):
        return (
            db.query(
                Turno,
                func.count(TurnoDiaSemana.trabajador_id.distinct()).label("asignados")
            )
            .outerjoin(
                TurnoDiaSemana,
                (TurnoDiaSemana.turno_id == Turno.turno_id) &
                (TurnoDiaSemana.deleted_at.is_(None))
            )
            .filter(Turno.deleted_at.is_(None))
            .group_by(Turno.turno_id)
            .all()
        )