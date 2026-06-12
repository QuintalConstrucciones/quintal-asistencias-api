from fastapi import APIRouter, Depends, status, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.usuario_sistema_model import UsuarioSistema
from app.schemas.incidencia_schema import IncidenciaCreate, IncidenciaResponse, IncidenciaUpdate, IncidenciaListResponse, MessageResponse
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

@router.patch("/{id}", response_model=IncidenciaResponse, status_code=status.HTTP_200_OK)
def update_incidencia(
    id: str,
    data: IncidenciaUpdate,
    db: Session = Depends(get_db),
    current_user: UsuarioSistema = Depends(get_current_user)
):
    """
    Editar de forma parcial una incidencia existente por su folio.
    
    - **Requisito de seguridad**: Cabecera 'Authorization: Bearer <token>' con un token JWT válido.
    - **Path Parameter**: 'id' representa el folio de la incidencia (ej: 'INC-001').
    - **Payload Opcional**: Campos a actualizar (tipo, observaciones, asistencia_id, trabajador_id).
    - **Respuesta**: Confirmación de la edición parcial exitosa con el folio.
    """
    incidencia_actualizada = IncidenciaService.update_incidencia(
        db=db,
        folio=id,
        data=data,
        current_user_id=current_user.usuario_sistema_id
    )
    if not incidencia_actualizada:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"La incidencia con folio '{id}' no existe en la base de datos."
        )
    return incidencia_actualizada


@router.get("", response_model=IncidenciaListResponse, status_code=status.HTTP_200_OK)
def listar_incidencias(
    buscar: str = Query(None, description="Filtra por nombre o número de empleado"),
    tipo: str = Query(None, description="Filtra por el enum de tipo de incidencia"),
    page: int = Query(1, ge=1, description="Número de página para la paginación"),
    per_page: int = Query(5, ge=1, le=100, description="Registros por página"),
    db: Session = Depends(get_db),
    current_user: UsuarioSistema = Depends(get_current_user)
):
    """
    Listar incidencias registradas con soporte de filtros por término de búsqueda (nombre o número de empleado),
    tipo de incidencia y paginación.
    """
    return IncidenciaService.list_incidencias(
        db=db,
        buscar=buscar,
        tipo=tipo,
        page=page,
        per_page=per_page
    )

@router.delete("/{id}", status_code=status.HTTP_200_OK)
def delete_incidencia(
    id: str,
    db: Session = Depends(get_db),
    current_user: UsuarioSistema = Depends(get_current_user)
):
    """
    Elimina (baja lógica) una incidencia existente por su folio (RF-49).

    - **Path Parameter**: 'id' representa el folio de la incidencia (ej: 'INC-001').
    """
    incidencia = IncidenciaService.delete_incidencia(db=db, folio=id)
    if not incidencia:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"La incidencia con folio '{id}' no existe en la base de datos o ya fue eliminada."
        )
    return {"folio": id, "mensaje": "Incidencia eliminada correctamente"}




