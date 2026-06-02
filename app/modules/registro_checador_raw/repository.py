from sqlalchemy.orm import Session
from sqlalchemy import select, asc
from datetime import datetime
from app.models.registro_checador_raw_model import RegistroChecadorRaw

class RegistroChecadorRawRepository:
    @staticmethod
    def create(
        db: Session,
        numero_registro: str | None,
        numero_empleado_raw: str,
        nombre_raw: str | None,
        tipo_asistencia: int,
        fecha_hora: datetime,
        importacion_id: int,
        asistencias_id: int | None = None,
        procesado: int = 0,
        resultado: str = "procesado",
    ) -> RegistroChecadorRaw:
        """Create a raw registro record.
        """
        registro = RegistroChecadorRaw(
            numero_registro=numero_registro,
            numero_empleado_raw=numero_empleado_raw,
            nombre_raw=nombre_raw,
            tipo_asistencia=tipo_asistencia,
            fecha_hora=fecha_hora,
            importacion_id=importacion_id,
            asistencia_id=asistencias_id,
            procesado=procesado,
            resultado=resultado,
        )
        db.add(registro)
        db.flush()
        return registro

    @staticmethod
    def get_first_by_employee_and_type(
        db: Session,
        importacion_id: int,
        numero_empleado_raw: str,
        tipo_asistencia: int,
    ) -> RegistroChecadorRaw | None:
        """Return the earliest raw registro for given employee and attendance type within the same importacion.
        """
        stmt = (
            select(RegistroChecadorRaw)
            .where(
                RegistroChecadorRaw.importacion_id == importacion_id,
                RegistroChecadorRaw.numero_empleado_raw == numero_empleado_raw,
                RegistroChecadorRaw.tipo_asistencia == tipo_asistencia,
            )
            .order_by(asc(RegistroChecadorRaw.fecha_hora))
            .limit(1)
        )
        result = db.execute(stmt).scalar_one_or_none()
        return result
    
    @staticmethod
    def get_by_importacion(db: Session, importacion_id: int) -> list[RegistroChecadorRaw]:
        stmt = select(RegistroChecadorRaw).where(
            RegistroChecadorRaw.importacion_id == importacion_id
        )
        return list(db.execute(stmt).scalars().all())
