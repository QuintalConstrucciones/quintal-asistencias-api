# Acceso a datos / repositorio para trabajador
from sqlalchemy.orm import Session
from typing import Tuple, List
from app.models.trabajador_model import Trabajador
from app.models.asistencia_model import Asistencia
from app.models.incidencia_model import Incidencia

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

    @staticmethod
    def get_incidencias_paginated(
        db: Session,
        trabajador_id: int,
        page: int,
        per_page: int
    ) -> Tuple[List[Incidencia], int]:
        """
        Obtiene las incidencias de un trabajador uniendo la tabla Incidencia con Asistencia,
        ordenado por fecha de asistencia de forma descendente y paginado.
        """
        query = db.query(Incidencia).join(
            Asistencia,
            Incidencia.asistencia_id == Asistencia.asistencia_id
        ).filter(
            Asistencia.trabajador_id == trabajador_id,
            Incidencia.deleted_at.is_(None),
            Asistencia.deleted_at.is_(None)
        )
        total = query.count()
        offset = (page - 1) * per_page
        resultados = query.order_by(Asistencia.fecha.desc()).offset(offset).limit(per_page).all()
        return resultados, total

    @staticmethod
    def soft_delete(db: Session, trabajador: Trabajador) -> Trabajador:
        """
        Realiza la baja lógica (soft delete) del trabajador de forma persistida.
        """
        from datetime import datetime
        trabajador.activo = 0
        trabajador.deleted_at = datetime.utcnow()
        db.commit()
        db.refresh(trabajador)
        return trabajador
