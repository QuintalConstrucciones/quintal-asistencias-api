from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from datetime import datetime, timedelta
from typing import Optional

from app.models.importacion_checador_model import ImportacionChecador
from app.models.registro_checador_raw_model import RegistroChecadorRaw
from app.models.trabajador_model import Trabajador
from app.models.asistencia_model import Asistencia
from app.models.turno_dia_semana_model import TurnoDiaSemana
from app.models.turno_model import Turno


class ImportacionRepository:

    # ─────────────────────────────────────────
    # Importacion checador
    # ─────────────────────────────────────────

    @staticmethod
    def crear_importacion(db: Session, ruta: str, importado_por: int) -> ImportacionChecador:
        importacion = ImportacionChecador(
            ruta=ruta,
            importado_por=importado_por,
            registros_procesados=0,
            duplicados_descartados=0,
            no_registrados=0,
            tiempo_proceso=0.0
        )
        db.add(importacion)
        db.flush()  # obtener el ID sin commitear aún
        return importacion

    @staticmethod
    def actualizar_contadores(
        db: Session,
        importacion: ImportacionChecador,
        procesados: int,
        duplicados: int,
        no_registrados: int,
        tiempo_proceso: float
    ) -> None:
        importacion.registros_procesados = procesados
        importacion.duplicados_descartados = duplicados
        importacion.no_registrados = no_registrados
        importacion.tiempo_proceso = tiempo_proceso
        db.flush()

    @staticmethod
    def listar_historial(db: Session, page: int = 1, per_page: int = 20):
        offset = (page - 1) * per_page
        total = db.query(func.count(ImportacionChecador.importacion_checador_id)).scalar()
        data = (
            db.query(ImportacionChecador)
            .filter(ImportacionChecador.deleted_at.is_(None))
            .order_by(ImportacionChecador.fecha_importacion.desc())
            .offset(offset)
            .limit(per_page)
            .all()
        )
        return total, data

    @staticmethod
    def obtener_por_id(db: Session, importacion_id: int) -> Optional[ImportacionChecador]:
        return (
            db.query(ImportacionChecador)
            .filter(
                ImportacionChecador.importacion_checador_id == importacion_id,
                ImportacionChecador.deleted_at.is_(None)
            )
            .first()
        )

    # ─────────────────────────────────────────
    # Deduplicación
    # ─────────────────────────────────────────

    @staticmethod
    def obtener_checadas_existentes(db: Session) -> set[tuple]:
        """
        Carga en memoria todas las combinaciones (empleado, fecha_hora)
        ya importadas. Se usa para saltar registros del archivo acumulativo
        que ya fueron procesados en importaciones anteriores.
        """
        resultados = db.query(
            RegistroChecadorRaw.numero_empleado_raw,
            RegistroChecadorRaw.fecha_hora
        ).all()
        return {(r.numero_empleado_raw, r.fecha_hora) for r in resultados}

    @staticmethod
    def existe_checada_cercana(
        db: Session,
        numero_empleado_raw: str,
        fecha_hora: datetime,
        segundos: int = 30,
        excluir_fecha_hora: Optional[datetime] = None
    ) -> bool:
        """
        Verifica si existe una checada del mismo empleado
        dentro de los N segundos anteriores o posteriores.
        Evita registrar doble checada del mismo empleado en el reloj.
        """
        desde = fecha_hora - timedelta(seconds=segundos)
        hasta = fecha_hora + timedelta(seconds=segundos)

        query = db.query(RegistroChecadorRaw).filter(
            RegistroChecadorRaw.numero_empleado_raw == numero_empleado_raw,
            RegistroChecadorRaw.fecha_hora >= desde,
            RegistroChecadorRaw.fecha_hora <= hasta
        )
        if excluir_fecha_hora:
            query = query.filter(RegistroChecadorRaw.fecha_hora != excluir_fecha_hora)

        return query.first() is not None

    # ─────────────────────────────────────────
    # Registro raw
    # ─────────────────────────────────────────

    @staticmethod
    def crear_registro_raw(
        db: Session,
        numero_registro: str,
        numero_empleado_raw: str,
        nombre_raw: Optional[str],
        tipo_asistencia: int,
        fecha_hora: datetime,
        resultado: str,
        importacion_id: int,
        asistencia_id: Optional[int] = None
    ) -> RegistroChecadorRaw:
        raw = RegistroChecadorRaw(
            numero_registro=numero_registro,
            numero_empleado_raw=numero_empleado_raw,
            nombre_raw=nombre_raw,
            tipo_asistencia=tipo_asistencia,
            fecha_hora=fecha_hora,
            resultado=resultado,
            importacion_id=importacion_id,
            asistencia_id=asistencia_id
        )
        db.add(raw)
        db.flush()
        return raw

    # ─────────────────────────────────────────
    # Trabajador
    # ─────────────────────────────────────────

    @staticmethod
    def buscar_trabajador(db: Session, numero_empleado: str) -> Optional[Trabajador]:
        return (
            db.query(Trabajador)
            .filter(
                Trabajador.numero_empleado == numero_empleado,
                Trabajador.activo == 1,
                Trabajador.deleted_at.is_(None)
            )
            .first()
        )

    # ─────────────────────────────────────────
    # Turno
    # ─────────────────────────────────────────

    @staticmethod
    def obtener_turno(db: Session, trabajador_id: int, fecha: datetime) -> Optional[Turno]:
        """
        Obtiene el turno del trabajador para una fecha dada.
        Prioridad: excepción del día > turno default.
        Respeta el rango fecha_inicio / fecha_fin.
        """
        from app.modules.importacion_checador.utils import obtener_dia_semana
        dia_semana = obtener_dia_semana(fecha)
        fecha_date = fecha.date()

        # 1. Buscar excepción para ese día
        excepcion = (
            db.query(TurnoDiaSemana)
            .filter(
                TurnoDiaSemana.trabajador_id == trabajador_id,
                TurnoDiaSemana.dia_semana == dia_semana,
                TurnoDiaSemana.es_default == 0,
                TurnoDiaSemana.fecha_inicio <= fecha_date,
                or_(
                    TurnoDiaSemana.fecha_fin.is_(None),
                    TurnoDiaSemana.fecha_fin >= fecha_date
                ),
                TurnoDiaSemana.deleted_at.is_(None)
            )
            .first()
        )

        turno_id = None
        if excepcion:
            turno_id = excepcion.turno_id
        else:
            # 2. Usar turno default
            default = (
                db.query(TurnoDiaSemana)
                .filter(
                    TurnoDiaSemana.trabajador_id == trabajador_id,
                    TurnoDiaSemana.es_default == 1,
                    TurnoDiaSemana.fecha_inicio <= fecha_date,
                    or_(
                        TurnoDiaSemana.fecha_fin.is_(None),
                        TurnoDiaSemana.fecha_fin >= fecha_date
                    ),
                    TurnoDiaSemana.deleted_at.is_(None)
                )
                .first()
            )
            if default:
                turno_id = default.turno_id

        if not turno_id:
            return None

        return db.query(Turno).filter(Turno.turno_id == turno_id).first()

    # ─────────────────────────────────────────
    # Asistencia
    # ─────────────────────────────────────────

    @staticmethod
    def buscar_asistencia_por_fecha(
        db: Session, trabajador_id: int, fecha: datetime
    ) -> Optional[Asistencia]:
        return (
            db.query(Asistencia)
            .filter(
                Asistencia.trabajador_id == trabajador_id,
                Asistencia.fecha == fecha.date(),
                Asistencia.deleted_at.is_(None)
            )
            .first()
        )

    @staticmethod
    def buscar_asistencia_abierta(
        db: Session, trabajador_id: int
    ) -> Optional[Asistencia]:
        """
        Busca la asistencia más reciente sin salida_real.
        Se usa para turno nocturno donde la salida es del día siguiente.
        """
        return (
            db.query(Asistencia)
            .filter(
                Asistencia.trabajador_id == trabajador_id,
                Asistencia.salida_real.is_(None),
                Asistencia.deleted_at.is_(None)
            )
            .order_by(Asistencia.fecha.desc())
            .first()
        )

    @staticmethod
    def crear_asistencia(
        db: Session,
        trabajador_id: int,
        fecha: datetime,
        entrada_real: Optional[datetime] = None,
        salida_real: Optional[datetime] = None
    ) -> Asistencia:
        asistencia = Asistencia(
            trabajador_id=trabajador_id,
            fecha=fecha.date(),
            entrada_real=entrada_real,
            salida_real=salida_real,
            estado='incompleta',
            tuvo_retardo=0,
            salio_antes=0
        )
        db.add(asistencia)
        db.flush()
        return asistencia

    @staticmethod
    def actualizar_entrada(
        db: Session, asistencia: Asistencia, entrada_real: datetime
    ) -> Asistencia:
        asistencia.entrada_real = entrada_real
        db.flush()
        return asistencia

    @staticmethod
    def actualizar_salida_y_estado(
        db: Session,
        asistencia: Asistencia,
        salida_real: datetime,
        turno: Optional[Turno]
    ) -> Asistencia:
        asistencia.salida_real = salida_real

        if turno and turno.hora_entrada and turno.hora_salida:
            # Calcular tuvo_retardo
            if asistencia.entrada_real:
                hora_entrada_real = asistencia.entrada_real.time()
                asistencia.tuvo_retardo = 1 if hora_entrada_real > turno.hora_entrada else 0

            # Calcular salio_antes
            hora_salida_real = salida_real.time()
            asistencia.salio_antes = 1 if hora_salida_real < turno.hora_salida else 0

        # Estado final
        if asistencia.entrada_real and asistencia.salida_real:
            asistencia.estado = 'puntual'
        else:
            asistencia.estado = 'incompleta'

        db.flush()
        return asistencia
