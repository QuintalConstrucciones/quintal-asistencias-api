from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.turno_schema import TurnoCreate, TurnoUpdate, TurnoResponse, TurnoListResponse
from app.modules.turno.service import TurnoService

router = APIRouter(prefix="/turnos", tags=["Turnos"])


@router.get("", response_model=TurnoListResponse)
def listar_turnos(
    incluir_descanso: bool = Query(
        True, description="Si es False, excluye el turno 'Descanso' del sistema"
    ),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return TurnoService.listar(db, incluir_descanso=incluir_descanso)


@router.post("", response_model=TurnoResponse)
def crear_turno(
    form: TurnoCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return TurnoService.crear(db, form)


@router.patch("/{turno_id}", response_model=TurnoResponse)
def actualizar_turno(
    turno_id: int,
    form: TurnoUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return TurnoService.actualizar(db, turno_id, form)


@router.delete("/{turno_id}")
def eliminar_turno(
    turno_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    TurnoService.eliminar(db, turno_id)
    return {"message": "ok"}
