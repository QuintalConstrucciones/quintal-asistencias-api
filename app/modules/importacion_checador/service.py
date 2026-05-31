from sqlalchemy.orm import Session
from app.modules.importacion_checador.repository import ImportacionChecadorRepository
from app.schemas.importacion_checador_schema import ImportacionChecadorResponse

class ImportacionChecadorService:
    @staticmethod
    def upload_file(db: Session, nombre_archivo: str, contenido_archivo: str, importado_por: int) -> ImportacionChecadorResponse:
        importacion = ImportacionChecadorRepository.create(
            db=db,
            nombre_archivo=nombre_archivo,
            contenido_archivo=contenido_archivo,
            importado_por=importado_por
        )
        return ImportacionChecadorResponse.model_validate(importacion)
