# app/routes/categoria_routes.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.categoria_schema import CategoriaListResponse
from app.modules.categoria.service import CategoriaService

router = APIRouter(prefix="/categorias", tags=["Categorías"])

@router.get("", response_model=CategoriaListResponse)
def listar_categorias(
    db: Session = Depends(get_db),
):
    return CategoriaService.listar(db)