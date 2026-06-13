# Acceso a datos / repositorio para incidencia
from sqlalchemy.orm import Session
from typing import Optional
from app.models.incidencia_model import Incidencia

class IncidenciaRepository:
    @staticmethod
    def get_all_folios(db: Session) -> list[str]:
        """
        Devuelve todos los folios que comienzan con 'INC-'. El cálculo del
        siguiente folio se hace numéricamente en el servicio para que no se rompa
        al pasar de INC-999 a INC-1000 (donde el orden alfabético fallaría).
        """
        filas = db.query(Incidencia.folio).filter(Incidencia.folio.like("INC-%")).all()
        return [f[0] for f in filas]

    @staticmethod
    def get_activa_por_asistencia(db: Session, asistencia_id: int) -> Incidencia | None:
        """
        Devuelve la incidencia activa (no eliminada) de una asistencia, si existe.
        Se usa para impedir registrar más de una incidencia por día/asistencia.
        """
        return (
            db.query(Incidencia)
            .filter(
                Incidencia.asistencia_id == asistencia_id,
                Incidencia.deleted_at.is_(None),
            )
            .first()
        )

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
        from sqlalchemy.orm import joinedload
        from app.models.asistencia_model import Asistencia
        from app.models.trabajador_model import Trabajador
        from typing import Optional

        query = db.query(Incidencia).join(
            Asistencia, Incidencia.asistencia_id == Asistencia.asistencia_id
        ).join(
            Trabajador, Asistencia.trabajador_id == Trabajador.trabajador_id
        ).options(
            # Evita N+1: precarga trabajador y usuario usados al formatear la lista.
            joinedload(Incidencia.asistencia).joinedload(Asistencia.trabajador),
            joinedload(Incidencia.usuario),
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


