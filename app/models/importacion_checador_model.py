from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import List, Optional
from app.core.database import Base

class ImportacionChecador(Base):
    __tablename__ = "importacion_checador"

    importacion_checador_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    fecha_importacion: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    nombre_archivo: Mapped[str] = mapped_column(String(255), nullable=False)
    contenido_archivo: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    importado_por: Mapped[int] = mapped_column(Integer, ForeignKey("usuario_sistema.usuario_sistema_id"), nullable=False)
    registros_procesados: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicados_descartados: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    no_registrados: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tiempo_proceso: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relaciones
    usuario: Mapped["UsuarioSistema"] = relationship("UsuarioSistema", back_populates="importaciones")
    registros_raw: Mapped[List["RegistroChecadorRaw"]] = relationship(
        "RegistroChecadorRaw", back_populates="importacion", cascade="all, delete-orphan"
    )
