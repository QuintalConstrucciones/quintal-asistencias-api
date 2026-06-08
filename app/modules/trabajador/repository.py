# Acceso a datos / repositorio para trabajador
from sqlalchemy.orm import Session
from typing import Tuple, List
from app.models.trabajador_model import Trabajador
from app.models.asistencia_model import Asistencia

class TrabajadorRepository:
    @staticmethod
    def get_by_id(db: Session, trabajador_id: int) -> Trabajador:
        """
        Obtiene un trabajador activo por su ID.
        """
        return (
            db.query(Trabajador)
            .filter(
                Trabajador.trabajador_id == trabajador_id,
                Trabajador.deleted_at.is_(None)
            )
            .first()
        )

    @staticmethod
    def get_asistencia_historial_paginated(
        db: Session,
        trabajador_id: int,
        page: int,
        per_page: int
    ) -> Tuple[List[Asistencia], int]:
        """
        Obtiene el historial de asistencias de un trabajador ordenado por fecha de forma descendente y paginado.
        """
        query = db.query(Asistencia).filter(
            Asistencia.trabajador_id == trabajador_id,
            Asistencia.deleted_at.is_(None)
        )
        total = query.count()
        offset = (page - 1) * per_page
        resultados = query.order_by(Asistencia.fecha.desc()).offset(offset).limit(per_page).all()
        return resultados, total
