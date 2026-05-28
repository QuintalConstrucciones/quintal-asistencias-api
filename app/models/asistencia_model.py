from sqlalchemy import String, Integer, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date, datetime
from typing import List, Optional
from app.core.database import Base

class Asistencia(Base):
    __tablename__ = "asistencia"

    asistencia_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    trabajador_id: Mapped[int] = mapped_column(Integer, ForeignKey("trabajador.trabajador_id"), nullable=False)
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    entrada_real: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    salida_real: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    estado: Mapped[str] = mapped_column(String(50), default="falta", nullable=False)  # puntual|falta|incompleta
    tuvo_retardo: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    salio_antes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    actividad: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relaciones
    trabajador: Mapped["Trabajador"] = relationship("Trabajador", back_populates="asistencias")
    incidencias: Mapped[List["Incidencia"]] = relationship(
        "Incidencia", back_populates="asistencia", cascade="all, delete-orphan"
    )
    registros_raw: Mapped[List["RegistroChecadorRaw"]] = relationship(
        "RegistroChecadorRaw", back_populates="asistencia"
    )
