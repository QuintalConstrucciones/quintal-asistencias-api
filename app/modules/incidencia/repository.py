# Acceso a datos / repositorio para incidencia
from sqlalchemy.orm import Session
from typing import Optional
from app.models.incidencia_model import Incidencia

class IncidenciaRepository:
    @staticmethod
    def get_last_folio(db: Session) -> str | None:
        """
        Consulta el último folio de incidencia que comience con 'INC-' en la base de datos,
        ordenándolos alfabéticamente de manera descendente.
        """
        last_inc = db.query(Incidencia).filter(
            Incidencia.folio.like("INC-%")
        ).order_by(Incidencia.folio.desc()).first()
        
        if last_inc:
            return last_inc.folio
        return None

    @staticmethod
    def create(db: Session, incidencia: Incidencia) -> Incidencia:
        """
        Guarda una nueva incidencia en la base de datos.
        """
        db.add(incidencia)
        db.commit()
        db.refresh(incidencia)
        return incidencia

    @staticmethod
    def get_by_folio(db: Session, folio: str) -> Incidencia | None:
        """
        Busca una incidencia en la base de datos por su folio.
        """
        return db.query(Incidencia).filter(Incidencia.folio == folio).first()

    @staticmethod
    def soft_delete(db: Session, incidencia: Incidencia) -> Incidencia:
        """
        Realiza la baja lógica (soft delete) de una incidencia.
        """
        from datetime import datetime
        incidencia.deleted_at = datetime.utcnow()
        db.commit()
        db.refresh(incidencia)
        return incidencia

    @staticmethod
    def list_incidencias(
        db: Session,
        buscar: Optional[str] = None,
        tipo: Optional[str] = None,
        page: int = 1,
        per_page: int = 5
    ):
        """
        Lista e filtra las incidencias registradas en el sistema.
        """
        from sqlalchemy import or_
        from app.models.asistencia_model import Asistencia
        from app.models.trabajador_model import Trabajador
        from typing import Optional

        query = db.query(Incidencia).join(
            Asistencia, Incidencia.asistencia_id == Asistencia.asistencia_id
        ).join(
            Trabajador, Asistencia.trabajador_id == Trabajador.trabajador_id
        ).filter(
            Incidencia.deleted_at.is_(None)
        )

        if tipo:
            query = query.filter(Incidencia.tipo == tipo)

        if buscar:
            search_pattern = f"%{buscar}%"
            query = query.filter(
                or_(
                    Trabajador.nombre.ilike(search_pattern),
                    Trabajador.apellido_paterno.ilike(search_pattern),
                    Trabajador.apellido_materno.ilike(search_pattern),
                    Trabajador.numero_empleado.ilike(search_pattern)
                )
            )

        total = query.count()
        offset = (page - 1) * per_page
        data = query.order_by(Incidencia.created_at.desc()).offset(offset).limit(per_page).all()
        return data, total

    @staticmethod
    def delete(db: Session, incidencia: Incidencia) -> None:
        """
        Elimina físicamente una incidencia de la base de datos.
        """
        db.delete(incidencia)
        db.commit()



