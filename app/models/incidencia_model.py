from sqlalchemy import String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import Optional
from app.core.database import Base

class Incidencia(Base):
    __tablename__ = "incidencia"

    folio: Mapped[str] = mapped_column(String(50), primary_key=True, index=True)
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)  # permiso_sin_goce|incapacidad_imss|accidente_trabajo|justificada
    observaciones: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    usuario_sistema_id: Mapped[int] = mapped_column("usuario_sistema", Integer, ForeignKey("usuario_sistema.usuario_sistema_id"), nullable=False)
    asistencia_id: Mapped[int] = mapped_column(Integer, ForeignKey("asistencia.asistencia_id"), nullable=False)

    # Relaciones
    usuario: Mapped["UsuarioSistema"] = relationship("UsuarioSistema", back_populates="incidencias")
    asistencia: Mapped["Asistencia"] = relationship("Asistencia", back_populates="incidencias")
