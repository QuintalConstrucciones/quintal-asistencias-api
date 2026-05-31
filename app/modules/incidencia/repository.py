# Acceso a datos / repositorio para incidencia
from sqlalchemy.orm import Session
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

