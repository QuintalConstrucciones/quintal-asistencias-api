from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from typing import Optional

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

    @staticmethod
    def get_by_id(db: Session, turno_id: int) -> Optional[Turno]:
        return (
            db.query(Turno)
            .filter(Turno.turno_id == turno_id, Turno.deleted_at.is_(None))
            .first()
        )

    @staticmethod
    def create(
        db: Session,
        nombre: str,
        hora_entrada,
        hora_salida,
        cruza_medianoche: int
    ) -> Turno:
        turno = Turno(
            nombre=nombre,
            hora_entrada=hora_entrada,
            hora_salida=hora_salida,
            cruza_medianoche=cruza_medianoche
        )
        db.add(turno)
        db.commit()
        db.refresh(turno)
        return turno

    @staticmethod
    def update(
        db: Session,
        turno: Turno,
        nombre: Optional[str] = None,
        hora_entrada=None,
        hora_salida=None,
        cruza_medianoche: Optional[int] = None
    ) -> Turno:
        if nombre is not None:
            turno.nombre = nombre
        if hora_entrada is not None:
            turno.hora_entrada = hora_entrada
        if hora_salida is not None:
            turno.hora_salida = hora_salida
        if cruza_medianoche is not None:
            turno.cruza_medianoche = cruza_medianoche
        turno.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(turno)
        return turno

    @staticmethod
    def delete(db: Session, turno: Turno) -> None:
        turno.deleted_at = datetime.utcnow()
        turno.activo = 0
        db.commit()
