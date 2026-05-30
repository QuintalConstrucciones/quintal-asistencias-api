# app/routes/categoria_routes.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.categoria_schema import CategoriaCreate, CategoriaListResponse, CategoriaResponse, CategoriaResponse, CategoriaUpdate
from app.modules.categoria.service import CategoriaService

router = APIRouter(prefix="/categorias", tags=["Categorías"])

@router.get("", response_model=CategoriaListResponse)
def listar_categorias(
    db: Session = Depends(get_db),
):
    return CategoriaService.listar(db)

@router.post("", response_model=CategoriaResponse)
def crear_categoria(
    form: CategoriaCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return CategoriaService.crear(db, form)

@router.patch("/{categoria_id}", response_model=CategoriaResponse)
def actualizar_categoria(
    categoria_id: int,
    form: CategoriaUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return CategoriaService.actualizar(db, categoria_id, form)

@router.delete("/{categoria_id}")
def eliminar_categoria(
    categoria_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    CategoriaService.eliminar(db, categoria_id)
    return {"message": "ok"}