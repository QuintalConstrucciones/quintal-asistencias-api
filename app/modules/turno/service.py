from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.modules.turno.repository import TurnoRepository
from app.schemas.turno_schema import TurnoCreate, TurnoUpdate, TurnoResponse, TurnoListResponse

# turno_id=1 es el turno Descanso creado por el sistema — no editable
TURNO_DESCANSO_ID = 1


def _calcular_cruza_medianoche(hora_entrada, hora_salida) -> int:
    """Si hora_salida < hora_entrada el turno cruza medianoche."""
    if hora_entrada and hora_salida:
        return 1 if hora_salida < hora_entrada else 0
    return 0


class TurnoService:

    @staticmethod
    def _es_descanso(turno) -> bool:
        """El turno de descanso del sistema (id reservado o sin hora de entrada)."""
        return turno.turno_id == TURNO_DESCANSO_ID or turno.hora_entrada is None

    @staticmethod
    def listar(db: Session, incluir_descanso: bool = True) -> TurnoListResponse:
        """
        Lista los turnos. Por defecto incluye el turno 'Descanso' (lo necesitan
        las excepciones de turno). La pantalla de turnos lo excluye, ya que es
        administrado por el sistema y no debe mostrarse al administrador.
        """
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
            for turno, asignados in turnos
            if incluir_descanso or not TurnoService._es_descanso(turno)
        ]
        return TurnoListResponse(total=len(data), data=data)

    @staticmethod
    def crear(db: Session, form: TurnoCreate) -> TurnoResponse:
        cruza = _calcular_cruza_medianoche(form.hora_entrada, form.hora_salida)
        turno = TurnoRepository.create(
            db,
            nombre=form.nombre,
            hora_entrada=form.hora_entrada,
            hora_salida=form.hora_salida,
            cruza_medianoche=cruza
        )
        return TurnoResponse(
            turno_id=turno.turno_id,
            nombre=turno.nombre,
            hora_entrada=turno.hora_entrada,
            hora_salida=turno.hora_salida,
            cruza_medianoche=turno.cruza_medianoche,
            activo=turno.activo,
            asignados=0
        )

    @staticmethod
    def actualizar(db: Session, turno_id: int, form: TurnoUpdate) -> TurnoResponse:
        if turno_id == TURNO_DESCANSO_ID:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El turno Descanso es del sistema y no puede modificarse"
            )

        turno = TurnoRepository.get_by_id(db, turno_id)
        if not turno:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Turno no encontrado"
            )

        if TurnoService._es_descanso(turno):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El turno Descanso es del sistema y no puede modificarse"
            )

        # Usar valores actuales si no se envían en el form
        nueva_entrada = form.hora_entrada or turno.hora_entrada
        nueva_salida = form.hora_salida or turno.hora_salida
        cruza = _calcular_cruza_medianoche(nueva_entrada, nueva_salida)

        turno = TurnoRepository.update(
            db, turno,
            nombre=form.nombre,
            hora_entrada=form.hora_entrada,
            hora_salida=form.hora_salida,
            cruza_medianoche=cruza
        )

        return TurnoResponse(
            turno_id=turno.turno_id,
            nombre=turno.nombre,
            hora_entrada=turno.hora_entrada,
            hora_salida=turno.hora_salida,
            cruza_medianoche=turno.cruza_medianoche,
            activo=turno.activo,
            asignados=0
        )

    @staticmethod
    def eliminar(db: Session, turno_id: int) -> None:
        if turno_id == TURNO_DESCANSO_ID:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El turno Descanso es del sistema y no puede eliminarse"
            )

        turno = TurnoRepository.get_by_id(db, turno_id)
        if not turno:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Turno no encontrado"
            )

        if TurnoService._es_descanso(turno):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El turno Descanso es del sistema y no puede eliminarse"
            )

        # Verificar que no tenga trabajadores asignados activos
        for t, asignados in TurnoRepository.get_all(db):
            if t.turno_id == turno_id and asignados > 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se puede eliminar un turno con trabajadores asignados"
                )

        TurnoRepository.delete(db, turno)
