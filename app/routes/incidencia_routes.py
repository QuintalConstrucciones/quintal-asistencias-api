from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.usuario_sistema_model import UsuarioSistema
from app.schemas.incidencia_schema import IncidenciaCreate, IncidenciaResponse
from app.modules.incidencia.service import IncidenciaService

router = APIRouter(prefix="/incidencias", tags=["Incidencias"])

@router.post("/create", response_model=IncidenciaResponse, status_code=status.HTTP_201_CREATED)
def create_incidencia(
    data: IncidenciaCreate,
    db: Session = Depends(get_db),
    current_user: UsuarioSistema = Depends(get_current_user)
):
    """
    Registrar una nueva incidencia en la base de datos.
    
    - **Requisito de seguridad**: Cabecera 'Authorization: Bearer <token>' con un token JWT válido.
    - **Generación de Folio**: El folio se genera automáticamente con formato secuencial (ej. INC-008).
    - **Autorización**: El ID del usuario actual que realiza la solicitud se asocia a la incidencia como la persona que la autoriza.
    """
    nueva_incidencia = IncidenciaService.create_incidencia(
        db=db,
        data=data,
        current_user_id=current_user.usuario_sistema_id
    )
    return nueva_incidencia
