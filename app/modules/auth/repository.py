from sqlalchemy.orm import Session
from app.models.usuario_sistema_model import UsuarioSistema

class AuthRepository:
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> UsuarioSistema | None:
        """
        Busca un usuario en la base de datos por su email.
        """
        return db.query(UsuarioSistema).filter(
            UsuarioSistema.email == email,
            UsuarioSistema.deleted_at.is_(None)  # Solo usuarios no eliminados (soft delete)
        ).first()
