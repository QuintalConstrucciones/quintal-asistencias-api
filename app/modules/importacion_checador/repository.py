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
        db.flush()      # envía el INSERT sin cerrar la transacción (el servicio hará el commit final)
        db.refresh(importacion)
        return importacion
