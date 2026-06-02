from sqlalchemy import String, Integer, SmallInteger, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import Optional
from app.core.database import Base


class RegistroChecadorRaw(Base):
    __tablename__ = "registro_checador_raw"

    __table_args__ = (
        # Constraint de unicidad para deduplicación
        # Inmune a reimportaciones de archivos acumulativos
        # y al reinicio del contador No del dispositivo
        UniqueConstraint("numero_empleado_raw", "fecha_hora", name="uq_raw_empleado_fecha"),
    )

    registro_checador_raw_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    numero_registro: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    numero_empleado_raw: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    nombre_raw: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    tipo_asistencia: Mapped[int] = mapped_column(SmallInteger, nullable=False)  # 1=entrada 2=salida
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    resultado: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # procesado|duplicado|empleado_no_encontrado
    importacion_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("importacion_checador.importacion_checador_id"), nullable=False, index=True
    )
    asistencia_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("asistencia.asistencia_id"), nullable=True
    )

    # Relaciones
    importacion: Mapped["ImportacionChecador"] = relationship(
        "ImportacionChecador", back_populates="registros_raw"
    )
    asistencia: Mapped[Optional["Asistencia"]] = relationship(
        "Asistencia", back_populates="registros_raw"
    )
