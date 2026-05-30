# app/modules/categoria/service.py
from sqlalchemy.orm import Session
from app.modules.categoria.repository import CategoriaRepository
from app.schemas.categoria_schema import CategoriaCreate, CategoriaResponse, CategoriaListResponse

class CategoriaService:
    @staticmethod
    def listar(db: Session) -> CategoriaListResponse:
        categorias = CategoriaRepository.get_all(db)
        data = [
            CategoriaResponse(
                categoria_id=cat.categoria_id,
                nombre=cat.nombre,
                descripcion=cat.descripcion,
                activo=cat.activo,
                trabajadores=trabajadores
            )
            for cat, trabajadores in categorias
        ]
        return CategoriaListResponse(total=len(data), data=data)
    
    @staticmethod
    def crear(db: Session, form: CategoriaCreate) -> CategoriaResponse:
        categoria = CategoriaRepository.create(db, nombre=form.nombre, descripcion=form.descripcion)
        return CategoriaResponse(
            categoria_id=categoria.categoria_id,
            nombre=categoria.nombre,
            descripcion=categoria.descripcion,
            activo=categoria.activo,
            trabajadores=0
        )