from sqlalchemy import Integer, SmallInteger, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date, datetime
from typing import Optional
from app.core.database import Base

class TurnoDiaSemana(Base):
    __tablename__ = "turno_dia_semana"

    turno_dia_semana_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    trabajador_id: Mapped[int] = mapped_column(Integer, ForeignKey("trabajador.trabajador_id"), nullable=False)
    dia_semana: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)  # null=default 0=dom 1=lun 2=mar 3=mie 4=jue 5=vie 6=sab
    turno_id: Mapped[int] = mapped_column(Integer, ForeignKey("turno.turno_id"), nullable=False)
    es_default: Mapped[int] = mapped_column(Integer, default=1, nullable=False)  # 0=excepcion 1=default
    fecha_inicio: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    fecha_fin: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relaciones
    trabajador: Mapped["Trabajador"] = relationship("Trabajador", back_populates="turnos_dia_semana")
    turno: Mapped["Turno"] = relationship("Turno", back_populates="turnos_dia_semana")
