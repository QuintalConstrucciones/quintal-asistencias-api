from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import date
from typing import List, Tuple, Optional
from app.models.trabajador_model import Trabajador
from app.models.asistencia_model import Asistencia
from app.models.categoria_model import Categoria
from app.models.turno_dia_semana_model import TurnoDiaSemana
from app.models.turno_model import Turno

class AsistenciaRepository:
    @staticmethod
    def get_trabajadores_con_asistencia(
        db: Session,
        fecha_consulta: date,
        page: int,
        per_page: int,
        estado: str = "todos",
        categoria: str = "todas",
        buscar: str = ""
    ) -> Tuple[List[Tuple[Trabajador, Optional[Asistencia]]], int]:
        """
        Obtiene los trabajadores activos y sus asistencias para una fecha dada,
        aplicando filtros de estado, categoría, término de búsqueda y paginación.
        Retorna una tupla (resultados, total_registros).
        """
        # Consulta base: solo trabajadores con registro de asistencia en la fecha dada
        query = db.query(Trabajador, Asistencia).join(
            Asistencia,
            and_(
                Asistencia.trabajador_id == Trabajador.trabajador_id,
                Asistencia.fecha == fecha_consulta,
                Asistencia.deleted_at.is_(None)
            )
        ).join(
            Categoria,
            Categoria.categoria_id == Trabajador.categoria_id
        ).filter(
            Trabajador.activo == 1,
            Trabajador.deleted_at.is_(None)
        )

        # Filtro de categoría
        if categoria and categoria.lower() != "todas":
            if categoria.isdigit():
                query = query.filter(Trabajador.categoria_id == int(categoria))
            else:
                query = query.filter(Categoria.nombre.ilike(categoria))

        # Filtro de búsqueda (buscar por nombre, apellidos o número de empleado)
        if buscar:
            search_pattern = f"%{buscar}%"
            query = query.filter(
                or_(
                    Trabajador.nombre.ilike(search_pattern),
                    Trabajador.apellido_paterno.ilike(search_pattern),
                    Trabajador.apellido_materno.ilike(search_pattern),
                    Trabajador.numero_empleado.ilike(search_pattern)
                )
            )

        # Filtro de estado de asistencia
        if estado and estado.lower() != "todos":
            query = query.filter(Asistencia.estado == estado)

        # Contar total de registros filtrados
        total = query.count()

        # Paginar y ordenar por ID de trabajador
        offset = (page - 1) * per_page
        resultados = query.order_by(Trabajador.trabajador_id).offset(offset).limit(per_page).all()

        return resultados, total

    @staticmethod
    def get_turno_for_trabajador(db: Session, trabajador_id: int, fecha_consulta: date) -> Optional[Turno]:
        """
        Determina el turno correspondiente de un trabajador para una fecha dada.
        Considera excepciones (es_default=0) y turnos por defecto para el día de la semana.
        """
        # 1. Buscar turno de excepción para esta fecha específica (es_default = 0)
        turno_excepcion = db.query(TurnoDiaSemana).filter(
            TurnoDiaSemana.trabajador_id == trabajador_id,
            TurnoDiaSemana.es_default == 0,
            TurnoDiaSemana.fecha_inicio <= fecha_consulta,
            TurnoDiaSemana.fecha_fin >= fecha_consulta,
            TurnoDiaSemana.deleted_at.is_(None)
        ).first()

        if turno_excepcion:
            return turno_excepcion.turno

        # 2. Si no hay excepción, buscar el turno default para el día de la semana
        # 0=dom, 1=lun, 2=mar, 3=mie, 4=jue, 5=vie, 6=sab
        dia_semana = (fecha_consulta.weekday() + 1) % 7

        turno_default = db.query(TurnoDiaSemana).filter(
            TurnoDiaSemana.trabajador_id == trabajador_id,
            TurnoDiaSemana.es_default == 1,
            TurnoDiaSemana.dia_semana == dia_semana,
            TurnoDiaSemana.deleted_at.is_(None)
        ).first()

        if turno_default:
            return turno_default.turno

        # 3. Fallback: buscar default general sin día de semana especificado
        turno_general = db.query(TurnoDiaSemana).filter(
            TurnoDiaSemana.trabajador_id == trabajador_id,
            TurnoDiaSemana.es_default == 1,
            TurnoDiaSemana.dia_semana.is_(None),
            TurnoDiaSemana.deleted_at.is_(None)
        ).first()

        if turno_general:
            return turno_general.turno

        return None

    @staticmethod
    def get_by_id(db: Session, asistencia_id: int) -> Optional[Asistencia]:
        """Obtiene una asistencia (no eliminada) por su ID."""
        return db.query(Asistencia).filter(
            Asistencia.asistencia_id == asistencia_id,
            Asistencia.deleted_at.is_(None)
        ).first()

    @staticmethod
    def set_actividad(db: Session, asistencia: Asistencia, actividad: Optional[str]) -> Asistencia:
        """Asigna o limpia la actividad de una asistencia y persiste el cambio."""
        asistencia.actividad = actividad
        db.commit()
        db.refresh(asistencia)
        return asistencia
