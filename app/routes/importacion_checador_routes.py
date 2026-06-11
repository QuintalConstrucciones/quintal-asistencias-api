from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.modules.importacion_checador.service import ImportacionService
from app.schemas.importacion_schema import (
    ImportacionResponse,
    ImportacionHistorialResponse,
    IgnorarNoRegistradoRequest,
    IgnorarNoRegistradoResponse,
)

router = APIRouter(prefix="/importacion", tags=["Importación"])


@router.post("/upload", response_model=ImportacionResponse)
async def importar_txt(
    archivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Importa un archivo TXT del reloj checador TIMEWORK A6W.

    El archivo es acumulativo — contiene todos los registros históricos
    del dispositivo. El sistema detecta automáticamente cuáles ya fueron
    importados y solo procesa los nuevos.
    """
    if not archivo.filename.endswith('.txt'):
        raise HTTPException(
            status_code=400,
            detail="Solo se aceptan archivos .txt del reloj checador"
        )

    contenido_bytes = await archivo.read()

    # Intentar decodificar (el reloj puede exportar en diferentes encodings)
    for encoding in ('utf-8', 'latin-1', 'cp1252'):
        try:
            contenido = contenido_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise HTTPException(
            status_code=400,
            detail="No se pudo leer el archivo. Verifica que sea un archivo TXT válido."
        )

    return ImportacionService.procesar_archivo(
        db=db,
        contenido=contenido,
        ruta=archivo.filename,
        importado_por=current_user.usuario_sistema_id
    )


@router.get("/historial", response_model=ImportacionHistorialResponse)
def obtener_historial(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Lista el historial de importaciones realizadas.
    """
    return ImportacionService.obtener_historial(db)


@router.post(
    "/{importacion_id}/no-registrados/ignorar",
    response_model=IgnorarNoRegistradoResponse
)
def ignorar_no_registrado(
    importacion_id: int,
    payload: IgnorarNoRegistradoRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Descarta las checadas de un ID no registrado.

    Marca como 'ignorado' todos los registros raw del número de empleado que
    quedaron como 'empleado_no_encontrado' y ajusta el contador de la importación.
    El descarte queda registrado en la bitácora (registro_checador_raw).
    """
    return ImportacionService.ignorar_no_registrado(
        db=db,
        importacion_id=importacion_id,
        numero_empleado_raw=payload.numero_empleado_raw
    )


@router.get("/{importacion_id}")
def obtener_detalle(
    importacion_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Detalle de una importación: contadores + registros procesados.
    """
    return ImportacionService.obtener_detalle(db, importacion_id)
