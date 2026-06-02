from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from datetime import datetime, timedelta
from typing import Optional

from app.models.importacion_checador_model import ImportacionChecador
from app.models.registro_checador_raw_model import RegistroChecadorRaw
from app.models.trabajador_model import Trabajador
from app.models.asistencia_model import Asistencia
from app.models.turno_dia_semana_model import TurnoDiaSemana
from app.models.turno_model import Turno


# ─────────────────────────────────────────
# Helpers de cálculo de asistencia
# ─────────────────────────────────────────

def _minutos_tarde(entrada: datetime, hora_turno) -> int:
    """
    Calcula los minutos de retraso respecto al turno.
    Valor negativo = llegó antes de la hora.
    """
    entrada_mins = entrada.hour * 60 + entrada.minute
    turno_mins = hora_turno.hour * 60 + hora_turno.minute
    return entrada_mins - turno_mins


def _calcular_flags_entrada(minutos_tarde: int) -> tuple[int, str]:
    """
    Aplica la política de tolerancia de la empresa:
    - <= 15 min → puntual (dentro de tolerancia), tuvo_retardo = 0
    - 15 a 30 min → retardo, tuvo_retardo = 1
    - > 30 min → falta por tardanza, tuvo_retardo = 0

    Retorna (tuvo_retardo, estado)
    El estado es 'incompleta' en casos normales porque aún no hay salida.
    """
    if minutos_tarde <= 15:
        return 0, 'incompleta'
    elif minutos_tarde <= 30:
        return 1, 'incompleta'
    else:
        return 0, 'falta'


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
        db.flush()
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
    # Deduplicacion
    # ─────────────────────────────────────────

    @staticmethod
    def obtener_checadas_existentes(db: Session) -> set[tuple]:
        """
        Retorna combinaciones (empleado, fecha_hora) ya procesadas o duplicadas.
        Los 'empleado_no_encontrado' se EXCLUYEN para poder reintentarlos
        despues de que el administrador registre al trabajador.
        """
        resultados = db.query(
            RegistroChecadorRaw.numero_empleado_raw,
            RegistroChecadorRaw.fecha_hora
        ).filter(
            RegistroChecadorRaw.resultado.in_(['procesado', 'duplicado'])
        ).all()
        return {(r.numero_empleado_raw, r.fecha_hora) for r in resultados}

    @staticmethod
    def existe_checada_cercana(
        db: Session,
        numero_empleado_raw: str,
        fecha_hora: datetime,
        segundos: int = 30
    ) -> bool:
        """
        Verifica si existe una checada PROCESADA del mismo empleado
        dentro de los N segundos. Solo revisa 'procesado' para no
        bloquear reintentos de 'empleado_no_encontrado'.
        """
        desde = fecha_hora - timedelta(seconds=segundos)
        hasta = fecha_hora + timedelta(seconds=segundos)

        return db.query(RegistroChecadorRaw).filter(
            RegistroChecadorRaw.numero_empleado_raw == numero_empleado_raw,
            RegistroChecadorRaw.fecha_hora >= desde,
            RegistroChecadorRaw.fecha_hora <= hasta,
            RegistroChecadorRaw.resultado == 'procesado'
        ).first() is not None

    # ─────────────────────────────────────────
    # Registro raw
    # ─────────────────────────────────────────

    @staticmethod
    def buscar_raw_no_encontrado(
        db: Session,
        numero_empleado_raw: str,
        fecha_hora: datetime
    ) -> Optional[RegistroChecadorRaw]:
        return db.query(RegistroChecadorRaw).filter(
            RegistroChecadorRaw.numero_empleado_raw == numero_empleado_raw,
            RegistroChecadorRaw.fecha_hora == fecha_hora,
            RegistroChecadorRaw.resultado == 'empleado_no_encontrado'
        ).first()

    @staticmethod
    def actualizar_raw_resultado(
        db: Session,
        raw: RegistroChecadorRaw,
        resultado: str,
        asistencia_id: Optional[int] = None
    ) -> RegistroChecadorRaw:
        raw.resultado = resultado
        raw.asistencia_id = asistencia_id
        db.flush()
        return raw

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

    @staticmethod
    def crear_o_actualizar_raw(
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
        """
        Inserta el raw si es nuevo.
        Si ya existe con 'empleado_no_encontrado', lo actualiza.
        Evita UniqueViolation al reimportar archivos acumulativos.
        """
        existente = ImportacionRepository.buscar_raw_no_encontrado(
            db, numero_empleado_raw, fecha_hora
        )
        if existente:
            return ImportacionRepository.actualizar_raw_resultado(
                db, existente, resultado, asistencia_id
            )
        return ImportacionRepository.crear_registro_raw(
            db, numero_registro, numero_empleado_raw, nombre_raw,
            tipo_asistencia, fecha_hora, resultado, importacion_id, asistencia_id
        )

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
        Prioridad: excepcion del dia > turno default.
        Respeta el rango fecha_inicio / fecha_fin.
        """
        from app.modules.importacion_checador.utils import obtener_dia_semana
        dia_semana = obtener_dia_semana(fecha)
        fecha_date = fecha.date()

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
        db: Session,
        trabajador_id: int,
        fecha_hora: datetime
    ) -> Optional[Asistencia]:
        """
        Busca la asistencia mas reciente sin salida_real dentro de
        los ultimos 2 dias respecto a la checada actual.

        El limite de 2 dias cubre cualquier turno nocturno real
        (entrada lunes noche, salida martes madrugada) y evita
        que asistencias antiguas sin cerrar reciban salidas incorrectas.

        No afecta al administrador que importa con dias de retraso:
        los registros se procesan en orden cronologico del archivo,
        por lo que cada entrada siempre precede a su salida.
        """
        limite = (fecha_hora - timedelta(days=2)).date()
        return (
            db.query(Asistencia)
            .filter(
                Asistencia.trabajador_id == trabajador_id,
                Asistencia.salida_real.is_(None),
                Asistencia.fecha >= limite,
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
        turno: Optional[Turno] = None,
        entrada_real: Optional[datetime] = None,
        salida_real: Optional[datetime] = None
    ) -> Asistencia:
        """
        Crea una asistencia calculando tuvo_retardo y estado
        según la política de tolerancia:
        - <= 15 min tarde → puntual
        - 15 a 30 min → retardo
        - > 30 min → falta por tardanza
        """
        tuvo_retardo = 0
        estado = 'incompleta'

        if entrada_real and turno and turno.hora_entrada:
            mins = _minutos_tarde(entrada_real, turno.hora_entrada)
            tuvo_retardo, estado = _calcular_flags_entrada(mins)

        asistencia = Asistencia(
            trabajador_id=trabajador_id,
            fecha=fecha.date(),
            entrada_real=entrada_real,
            salida_real=salida_real,
            estado=estado,
            tuvo_retardo=tuvo_retardo,
            salio_antes=0
        )
        db.add(asistencia)
        db.flush()
        return asistencia

    @staticmethod
    def actualizar_entrada(
        db: Session,
        asistencia: Asistencia,
        entrada_real: datetime,
        turno: Optional[Turno] = None
    ) -> Asistencia:
        """
        Actualiza la entrada y recalcula tuvo_retardo y estado.
        """
        asistencia.entrada_real = entrada_real

        if turno and turno.hora_entrada:
            mins = _minutos_tarde(entrada_real, turno.hora_entrada)
            tuvo_retardo, estado = _calcular_flags_entrada(mins)
            asistencia.tuvo_retardo = tuvo_retardo
            asistencia.estado = estado

        db.flush()
        return asistencia

    @staticmethod
    def actualizar_salida_y_estado(
        db: Session,
        asistencia: Asistencia,
        salida_real: datetime,
        turno: Optional[Turno] = None
    ) -> Asistencia:
        """
        Registra la salida y calcula salio_antes.

        Si el estado ya es 'falta' (por tardanza > 30 min),
        se conserva — la salida no rehabilita una falta.

        Solo se actualiza a 'puntual' si el estado era 'incompleta'.
        """
        asistencia.salida_real = salida_real

        # No sobreescribir falta por tardanza
        if asistencia.estado != 'falta':
            asistencia.estado = 'puntual'

        # Calcular salio_antes
        if turno and turno.hora_salida:
            hora_salida_real = salida_real.time()
            asistencia.salio_antes = 1 if hora_salida_real < turno.hora_salida else 0

        db.flush()
        return asistencia
