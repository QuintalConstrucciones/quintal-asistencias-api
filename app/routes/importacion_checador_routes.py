from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.importacion_checador_schema import ImportacionChecadorResponse
from app.modules.importacion_checador.service import ImportacionChecadorService

router = APIRouter(prefix="/importacion", tags=["Importación Checador"])

@router.post("/upload", response_model=ImportacionChecadorResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    # Validar que el archivo sea un .txt
    if not file.filename.endswith(".txt"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo se permiten archivos con extensión .txt"
        )
    
    # Leer el contenido del archivo
    try:
        content_bytes = await file.read()
        # Intentar decodificar como utf-8
        contenido_archivo = content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        try:
            # Si utf-8 falla, intentar con latin-1 que es común en Windows
            contenido_archivo = content_bytes.decode("latin-1")
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo decodificar el archivo. Asegúrese de que sea texto plano legible."
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al leer el archivo: {str(e)}"
        )
        
    return ImportacionChecadorService.upload_file(
        db=db,
        nombre_archivo=file.filename,
        contenido_archivo=contenido_archivo,
        importado_por=current_user.usuario_sistema_id
    )
