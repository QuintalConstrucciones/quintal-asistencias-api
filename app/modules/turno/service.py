from sqlalchemy.orm import Session
from app.modules.turno.repository import TurnoRepository
from app.schemas.turno_schema import TurnoResponse, TurnoListResponse

class TurnoService:
    @staticmethod
    def listar(db: Session) -> TurnoListResponse:
        turnos = TurnoRepository.get_all(db)
        data = [
            TurnoResponse(
                turno_id=turno.turno_id,
                nombre=turno.nombre,
                hora_entrada=turno.hora_entrada,
                hora_salida=turno.hora_salida,
                cruza_medianoche=turno.cruza_medianoche,
                activo=turno.activo,
                asignados=asignados
            )
            for turno, asignados in turnos  # ← desempaquetar tupla
        ]
        return TurnoListResponse(total=len(data), data=data)