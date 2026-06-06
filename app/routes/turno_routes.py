# app/routes/categoria_routes.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.turno_schema import TurnoListResponse
from app.modules.turno.service import TurnoService

router = APIRouter(prefix="/turnos", tags=["Turnos"])

@router.get("", response_model=TurnoListResponse)
def listar_turnos(
    db: Session = Depends(get_db),
):
    return TurnoService.listar(db)# Rutas / Endpoints de FastAPI para turno
