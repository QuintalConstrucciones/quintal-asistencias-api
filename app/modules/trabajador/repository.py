# Acceso a datos / repositorio para trabajador
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
from typing import Optional, Tuple, List
from app.models.trabajador_model import Trabajador
from app.models.asistencia_model import Asistencia
from app.models.incidencia_model import Incidencia
from app.models.categoria_model import Categoria
from app.models.turno_dia_semana_model import TurnoDiaSemana
from app.models.turno_model import Turno

class TrabajadorRepository:
    @staticmethod
    def get_by_id(db: Session, trabajador_id: int) -> Optional[Trabajador]:
        """Obtiene un trabajador (no eliminado) por su ID."""
        return (
            db.query(Trabajador)
            .filter(
                Trabajador.trabajador_id == trabajador_id,
                Trabajador.deleted_at.is_(None)
            )
            .first()
        )

    @staticmethod
    def get_by_id_incluyendo_inactivos(db: Session, trabajador_id: int) -> Optional[Trabajador]:
        """
        Obtiene un trabajador por su ID sin filtrar por deleted_at.
        Los trabajadores dados de baja (activo=0, deleted_at seteado) también deben
        poder consultarse en las vistas de solo lectura (detalle, historial de
        asistencia e incidencias).
        """
        return (
            db.query(Trabajador)
            .filter(Trabajador.trabajador_id == trabajador_id)
            .first()
        )

    @staticmethod
    def get_by_numero_empleado(db: Session, numero_empleado: str) -> Optional[Trabajador]:
        """Verifica si ya existe un trabajador con el mismo número de empleado."""
        return (
            db.query(Trabajador)
            .filter(
                Trabajador.numero_empleado == numero_empleado,
                Trabajador.deleted_at.is_(None)
            )
            .first()
        )

    @staticmethod
    def get_by_curp(db: Session, curp: str) -> Optional[Trabajador]:
        """Verifica si ya existe un trabajador con la misma CURP."""
        return (
            db.query(Trabajador)
            .filter(
                Trabajador.curp == curp,
                Trabajador.deleted_at.is_(None)
            )
            .first()
        )

    @staticmethod
    def get_by_nss(db: Session, nss: str) -> Optional[Trabajador]:
        """Verifica si ya existe un trabajador con el mismo NSS."""
        return (
            db.query(Trabajador)
            .filter(
                Trabajador.nss == nss,
                Trabajador.deleted_at.is_(None)
            )
            .first()
        )

    @staticmethod
    def create(
        db: Session,
        numero_empleado: str,
        nombre: str,
        apellido_paterno: str,
        apellido_materno: Optional[str],
        curp: Optional[str],
        nss: Optional[str],
        fecha_nacimiento: Optional[date],
        fecha_ingreso: Optional[date],
        categoria_id: int,
    ) -> Trabajador:
        """
        Persiste un nuevo trabajador. Usa flush() para obtener el trabajador_id
        antes del commit, de modo que los registros de turno_dia_semana puedan
        referenciarlo en la misma transacción.
        """
        trabajador = Trabajador(
            numero_empleado=numero_empleado,
            nombre=nombre,
            apellido_paterno=apellido_paterno,
            apellido_materno=apellido_materno,
            curp=curp,
            nss=nss,
            fecha_nacimiento=fecha_nacimiento,
            fecha_ingreso=fecha_ingreso,
            categoria_id=categoria_id,
            activo=1,
        )
        db.add(trabajador)
        db.flush()   # Obtiene el ID sin hacer commit
        return trabajador

    @staticmethod
    def create_turno_dia_semana(
        db: Session,
        trabajador_id: int,
        turno_id: int,
        es_default: int,
        dia_semana: Optional[int],
        fecha_inicio: Optional[date],
    ) -> TurnoDiaSemana:
        """
        Crea un registro en turno_dia_semana.
          - es_default=1, dia_semana=None  → turno general del trabajador.
          - es_default=0, dia_semana=0..6  → excepción por día de semana.
        fecha_fin queda en NULL (se actualiza cuando se cambie el turno).
        """
        tds = TurnoDiaSemana(
            trabajador_id=trabajador_id,
            turno_id=turno_id,
            es_default=es_default,
            dia_semana=dia_semana,
            fecha_inicio=fecha_inicio,
            fecha_fin=None,
        )
        db.add(tds)
        return tds

    @staticmethod
    def update(
        db: Session,
        trabajador: Trabajador,
        numero_empleado: str,
        nombre: str,
        apellido_paterno: str,
        apellido_materno: Optional[str],
        curp: Optional[str],
        nss: Optional[str],
        fecha_nacimiento: Optional[date],
        fecha_ingreso: Optional[date],
        categoria_id: int,
    ) -> Trabajador:
        """Actualiza los datos generales de un trabajador (sin commit)."""
        trabajador.numero_empleado = numero_empleado
        trabajador.nombre = nombre
        trabajador.apellido_paterno = apellido_paterno
        trabajador.apellido_materno = apellido_materno
        trabajador.curp = curp
        trabajador.nss = nss
        trabajador.fecha_nacimiento = fecha_nacimiento
        trabajador.fecha_ingreso = fecha_ingreso
        trabajador.categoria_id = categoria_id
        return trabajador

    @staticmethod
    def soft_delete_turnos_dia_semana(db: Session, trabajador_id: int) -> None:
        """
        Marca como eliminados (deleted_at) todos los turno_dia_semana activos del
        trabajador. Se usa al editar para reemplazarlos por la nueva configuración.
        """
        registros = (
            db.query(TurnoDiaSemana)
            .filter(
                TurnoDiaSemana.trabajador_id == trabajador_id,
                TurnoDiaSemana.deleted_at.is_(None)
            )
            .all()
        )
        ahora = datetime.utcnow()
        for tds in registros:
            tds.deleted_at = ahora

    @staticmethod
    def get_detalle(db: Session, trabajador_id: int):
        """
        Retorna (trabajador, turno_default, excepciones_tds) para construir el detalle.
        turno_default es el Turno con es_default=1 y dia_semana IS NULL.
        excepciones_tds son los TurnoDiaSemana con es_default=1 y dia_semana IS NOT NULL.
        Incluye trabajadores dados de baja (deleted_at seteado) para poder ver su detalle.
        """
        trabajador = (
            db.query(Trabajador)
            .filter(Trabajador.trabajador_id == trabajador_id)
            .first()
        )
        if not trabajador:
            return None, None, []

        turno_default_tds = (
            db.query(TurnoDiaSemana)
            .filter(
                TurnoDiaSemana.trabajador_id == trabajador_id,
                TurnoDiaSemana.es_default == 1,
                TurnoDiaSemana.dia_semana.is_(None),
                TurnoDiaSemana.deleted_at.is_(None)
            )
            .first()
        )
        turno_default = turno_default_tds.turno if turno_default_tds else None

        excepciones_tds = (
            db.query(TurnoDiaSemana)
            .filter(
                TurnoDiaSemana.trabajador_id == trabajador_id,
                TurnoDiaSemana.es_default == 0,
                TurnoDiaSemana.dia_semana.isnot(None),
                TurnoDiaSemana.deleted_at.is_(None)
            )
            .order_by(TurnoDiaSemana.dia_semana)
            .all()
        )

        return trabajador, turno_default, excepciones_tds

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
        )

        # Inactivos: activo=0 con deleted_at seteado (baja lógica)
        # Activos (default): solo deleted_at IS NULL y activo=1
        if activo == 0:
            query = query.filter(Trabajador.activo == 0)
        else:
            query = query.filter(
                Trabajador.activo == 1,
                Trabajador.deleted_at.is_(None)
            )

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
        # Orden numérico natural por número de empleado (1, 2, 10, 300, 1000...).
        # Se ordena por longitud y luego por valor para evitar el orden alfabético
        # ("300" después de "1000") sin arriesgar un CAST que rompería la lista si
        # algún número no fuera puramente numérico.
        resultados = (
            query
            .order_by(func.length(Trabajador.numero_empleado).asc(), Trabajador.numero_empleado.asc())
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
