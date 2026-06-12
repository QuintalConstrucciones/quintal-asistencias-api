from sqlalchemy.orm import Session
from app.models.usuario_sistema_model import UsuarioSistema

class AuthRepository:
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> UsuarioSistema | None:
        return db.query(UsuarioSistema).filter(
            UsuarioSistema.email == email,
            UsuarioSistema.deleted_at.is_(None)
        ).first()

    @staticmethod
    def update_password(db: Session, user: UsuarioSistema, hashed_password: str) -> None:
        user.password = hashed_password
        db.commit()
