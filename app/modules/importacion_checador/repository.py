from sqlalchemy.orm import Session
from datetime import datetime
from app.models.importacion_checador_model import ImportacionChecador

class ImportacionChecadorRepository:
    @staticmethod
    def create(db: Session, nombre_archivo: str, contenido_archivo: str, importado_por: int) -> ImportacionChecador:
        importacion = ImportacionChecador(
            nombre_archivo=nombre_archivo,
            contenido_archivo=contenido_archivo,
            importado_por=importado_por,
            fecha_importacion=datetime.utcnow()
        )
        db.add(importacion)
        db.commit()
        db.refresh(importacion)
        return importacion
