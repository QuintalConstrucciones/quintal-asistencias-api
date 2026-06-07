from sqlalchemy import String, Integer, Time, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import time, datetime
from typing import List, Optional
from app.core.database import Base


class Turno(Base):
    __tablename__ = "turno"

    turno_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    hora_entrada: Mapped[Optional[time]] = mapped_column(Time, nullable=True)   # NULL = Descanso
    hora_salida: Mapped[Optional[time]] = mapped_column(Time, nullable=True)    # NULL = Descanso
    cruza_medianoche: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    activo: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    turnos_dia_semana: Mapped[List["TurnoDiaSemana"]] = relationship(
        "TurnoDiaSemana", back_populates="turno", cascade="all, delete-orphan"
    )
