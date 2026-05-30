# app/modules/categoria/service.py
from sqlalchemy.orm import Session
from starlette import status
from starlette.exceptions import HTTPException
from app.modules.categoria.repository import CategoriaRepository
from app.schemas.categoria_schema import CategoriaCreate, CategoriaResponse, CategoriaListResponse, CategoriaUpdate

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
        
    @staticmethod
    def actualizar(db: Session, categoria_id: int, form: CategoriaUpdate) -> CategoriaResponse:
        categoria = CategoriaRepository.get_by_id(db, categoria_id)
        if not categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Categoría no encontrada"
            )
        categoria = CategoriaRepository.update(db, categoria, nombre=form.nombre, descripcion=form.descripcion)
        return CategoriaResponse(
            categoria_id=categoria.categoria_id,
            nombre=categoria.nombre,
            descripcion=categoria.descripcion,
            activo=categoria.activo,
            trabajadores=0
        )
        
    @staticmethod
    def eliminar(db: Session, categoria_id: int):
        categoria = CategoriaRepository.get_by_id(db, categoria_id)
        if not categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Categoría no encontrada"
            )
        # Verificar que no tenga trabajadores activos
        categorias = CategoriaRepository.get_all(db)
        for cat, trabajadores in categorias:
            if cat.categoria_id == categoria_id and trabajadores > 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se puede eliminar una categoría con trabajadores activos"
                )
        CategoriaRepository.delete(db, categoria)