# app/modules/categoria/repository.py
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.categoria_model import Categoria
from app.models.trabajador_model import Trabajador

class CategoriaRepository:
    @staticmethod
    def get_all(db: Session):
        return (
            db.query(
                Categoria,
                func.count(Trabajador.trabajador_id).label("trabajadores")
            )
            .outerjoin(Trabajador, (Trabajador.categoria_id == Categoria.categoria_id) & (Trabajador.activo == 1))
            .filter(Categoria.deleted_at.is_(None))
            .group_by(Categoria.categoria_id)
            .all()
        )
        
    @staticmethod
    def create(db: Session, nombre: str, descripcion: str = None):
        categoria = Categoria(nombre=nombre, descripcion=descripcion)
        db.add(categoria)
        db.commit()
        db.refresh(categoria)
        return categoria