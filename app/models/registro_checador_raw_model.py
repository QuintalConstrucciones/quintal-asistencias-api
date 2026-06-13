from sqlalchemy import String, Integer, SmallInteger, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import Optional
from app.core.database import Base


# Enum nativo de PostgreSQL (ya existe en la BD, no recrear)
resultado_raw_enum = ENUM(
    'procesado',
    'duplicado',
    'empleado_no_encontrado',
    'ignorado',
    name='resultado_raw',
    create_type=False
)


class RegistroChecadorRaw(Base):
    __tablename__ = "registro_checador_raw"

    __table_args__ = (
        UniqueConstraint("numero_empleado_raw", "fecha_hora", name="uq_raw_empleado_fecha"),
    )

    registro_checador_raw_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    numero_registro: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    numero_empleado_raw: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    nombre_raw: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    tipo_asistencia: Mapped[int] = mapped_column(SmallInteger, nullable=False)  # 0=entrada 1=salida (IOMd del checador)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    resultado: Mapped[Optional[str]] = mapped_column(resultado_raw_enum, nullable=True)
    importacion_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("importacion_checador.importacion_checador_id"), nullable=False, index=True
    )
    asistencia_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("asistencia.asistencia_id"), nullable=True
    )

    importacion: Mapped["ImportacionChecador"] = relationship(
        "ImportacionChecador", back_populates="registros_raw"
    )
    asistencia: Mapped[Optional["Asistencia"]] = relationship(
        "Asistencia", back_populates="registros_raw"
    )
