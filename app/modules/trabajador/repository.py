# Acceso a datos / repositorio para trabajador
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import Optional, Tuple, List
from app.models.trabajador_model import Trabajador
from app.models.asistencia_model import Asistencia
from app.models.incidencia_model import Incidencia
from app.models.categoria_model import Categoria
from app.models.turno_dia_semana_model import TurnoDiaSemana
from app.models.turno_model import Turno

class TrabajadorRepository:
    @staticmethod
    def get_by_id(db: Session, trabajador_id: int) -> Trabajador:
        """
        Obtiene un trabajador activo por su ID.
        """
        return (
            db.query(Trabajador)
            .filter(
                Trabajador.trabajador_id == trabajador_id,
                Trabajador.deleted_at.is_(None)
            )
            .first()
        )

    @staticmethod
    def get_trabajadores_paginated(
        db: Session,
        buscar: Optional[str],
        categoria_id: Optional[int],
        turno_id: Optional[int],
        activo: Optional[int],
        page: int,
        per_page: int
    ) -> Tuple[List[tuple], int]:
        """
        Obtiene trabajadores con filtros de búsqueda, categoría, turno y estado.
        Hace LEFT OUTER JOIN al turno general del trabajador (es_default=1,
        dia_semana IS NULL) para exponer turno_nombre y turno_horario.
        Por defecto retorna solo trabajadores activos (activo=1).
        """
        # Alias del turno default general del trabajador
        tds = TurnoDiaSemana

        query = (
            db.query(Trabajador, Categoria, Turno)
            .join(Categoria, Categoria.categoria_id == Trabajador.categoria_id)
            .outerjoin(
                tds,
                and_(
                    tds.trabajador_id == Trabajador.trabajador_id,
                    tds.es_default == 1,
                    tds.dia_semana.is_(None),
                    tds.deleted_at.is_(None)
                )
            )
            .outerjoin(Turno, Turno.turno_id == tds.turno_id)
            .filter(Trabajador.deleted_at.is_(None))
        )

        # Filtro activo: por defecto solo activos
        if activo is None:
            query = query.filter(Trabajador.activo == 1)
        else:
            query = query.filter(Trabajador.activo == activo)

        # Filtro búsqueda: nombre, apellidos o número de empleado
        if buscar:
            pattern = f"%{buscar}%"
            query = query.filter(
                or_(
                    Trabajador.nombre.ilike(pattern),
                    Trabajador.apellido_paterno.ilike(pattern),
                    Trabajador.apellido_materno.ilike(pattern),
                    Trabajador.numero_empleado.ilike(pattern)
                )
            )

        # Filtro categoría
        if categoria_id is not None:
            query = query.filter(Trabajador.categoria_id == categoria_id)

        # Filtro turno
        if turno_id is not None:
            query = query.filter(tds.turno_id == turno_id)

        total = query.count()
        offset = (page - 1) * per_page
        resultados = (
            query
            .order_by(Trabajador.numero_empleado.asc())
            .offset(offset)
            .limit(per_page)
            .all()
        )
        return resultados, total

    @staticmethod
    def get_asistencia_historial_paginated(
        db: Session,
        trabajador_id: int,
        page: int,
        per_page: int
    ) -> Tuple[List[Asistencia], int]:
        """
        Obtiene el historial de asistencias de un trabajador ordenado por fecha de forma descendente y paginado.
        """
        query = db.query(Asistencia).filter(
            Asistencia.trabajador_id == trabajador_id,
            Asistencia.deleted_at.is_(None)
        )
        total = query.count()
        offset = (page - 1) * per_page
        resultados = query.order_by(Asistencia.fecha.desc()).offset(offset).limit(per_page).all()
        return resultados, total

    @staticmethod
    def get_incidencias_paginated(
        db: Session,
        trabajador_id: int,
        page: int,
        per_page: int
    ) -> Tuple[List[Incidencia], int]:
        """
        Obtiene las incidencias de un trabajador uniendo la tabla Incidencia con Asistencia,
        ordenado por fecha de asistencia de forma descendente y paginado.
        """
        query = db.query(Incidencia).join(
            Asistencia,
            Incidencia.asistencia_id == Asistencia.asistencia_id
        ).filter(
            Asistencia.trabajador_id == trabajador_id,
            Incidencia.deleted_at.is_(None),
            Asistencia.deleted_at.is_(None)
        )
        total = query.count()
        offset = (page - 1) * per_page
        resultados = query.order_by(Asistencia.fecha.desc()).offset(offset).limit(per_page).all()
        return resultados, total

    @staticmethod
    def soft_delete(db: Session, trabajador: Trabajador) -> Trabajador:
        """
        Realiza la baja lógica (soft delete) del trabajador de forma persistida.
        """
        from datetime import datetime
        trabajador.activo = 0
        trabajador.deleted_at = datetime.utcnow()
        db.commit()
        db.refresh(trabajador)
        return trabajador
