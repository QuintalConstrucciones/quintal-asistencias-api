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
    def get_by_id(db: Session, categoria_id: int):
        return (
            db.query(Categoria)
            .filter(Categoria.categoria_id == categoria_id, Categoria.deleted_at.is_(None))
            .first()
        )
        
    @staticmethod
    def create(db: Session, nombre: str, descripcion: str = None):
        categoria = Categoria(nombre=nombre, descripcion=descripcion)
        db.add(categoria)
        db.commit()
        db.refresh(categoria)
        return categoria
    
    @staticmethod
    def update(db: Session, categoria: Categoria, nombre: str = None, descripcion: str = None):
        if nombre is not None:
            categoria.nombre = nombre
        if descripcion is not None:
            categoria.descripcion = descripcion
        db.commit()
        db.refresh(categoria)
        return categoria
    
    @staticmethod
    def delete(db: Session, categoria: Categoria):
        from datetime import datetime
        categoria.deleted_at = datetime.now()
        categoria.activo = 0
        db.commit()
