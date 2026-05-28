from sqlalchemy import String, Integer, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date, datetime
from typing import List, Optional
from app.core.database import Base

class Trabajador(Base):
    __tablename__ = "trabajador"

    trabajador_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    numero_empleado: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    apellido_paterno: Mapped[str] = mapped_column(String(100), nullable=False)
    apellido_materno: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    curp: Mapped[Optional[str]] = mapped_column(String(18), unique=True, nullable=True)
    nss: Mapped[Optional[str]] = mapped_column(String(11), unique=True, nullable=True)
    fecha_ingreso: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    fecha_nacimiento: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    activo: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    categoria_id: Mapped[int] = mapped_column(Integer, ForeignKey("categoria.categoria_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relaciones
    categoria: Mapped["Categoria"] = relationship("Categoria", back_populates="trabajadores")
    turnos_dia_semana: Mapped[List["TurnoDiaSemana"]] = relationship(
        "TurnoDiaSemana", back_populates="trabajador", cascade="all, delete-orphan"
    )
    asistencias: Mapped[List["Asistencia"]] = relationship(
        "Asistencia", back_populates="trabajador", cascade="all, delete-orphan"
    )
