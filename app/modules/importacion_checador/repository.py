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
    entrada_mins = entrada.hour * 60 + entrada.minute
    turno_mins = hora_turno.hour * 60 + hora_turno.minute
    return entrada_mins - turno_mins


def _calcular_flags_entrada(minutos_tarde: int) -> tuple[int, str]:
    """
    Política de tolerancia:
    - <= 15 min → puntual, tuvo_retardo = 0
    - 15 a 30 min → retardo, tuvo_retardo = 1
    - > 30 min → falta por tardanza, tuvo_retardo = 0
    """
    if minutos_tarde <= 15:
        return 0, 'incompleta'
    elif minutos_tarde <= 30:
        return 1, 'incompleta'
    else:
        return 0, 'falta'


class ImportacionRepository:

    # ─────────────────────────────────────────
    # Carga masiva para caché en memoria
    # ─────────────────────────────────────────

    @staticmethod
    def cargar_trabajadores(db: Session) -> dict[str, Trabajador]:
        """
        Carga todos los trabajadores activos en un dict.
        Reemplaza N queries individuales por una sola.
        """
        trabajadores = (
            db.query(Trabajador)
            .filter(Trabajador.activo == 1, Trabajador.deleted_at.is_(None))
            .all()
        )
        return {t.numero_empleado: t for t in trabajadores}

    @staticmethod
    def cargar_config_turnos(db: Session) -> tuple[dict, dict]:
        """
        Carga todos los turnos y turno_dia_semana en memoria.
        Retorna:
        - turnos_dict: {turno_id: Turno}
        - tds_por_trabajador: {trabajador_id: [TurnoDiaSemana]}
        """
        turnos = db.query(Turno).all()
        turnos_dict = {t.turno_id: t for t in turnos}

        tds_all = (
            db.query(TurnoDiaSemana)
            .filter(TurnoDiaSemana.deleted_at.is_(None))
            .all()
        )
        tds_por_trabajador: dict[int, list] = {}
        for tds in tds_all:
            if tds.trabajador_id not in tds_por_trabajador:
                tds_por_trabajador[tds.trabajador_id] = []
            tds_por_trabajador[tds.trabajador_id].append(tds)

        return turnos_dict, tds_por_trabajador

    @staticmethod
    def cargar_asistencias_abiertas(db: Session) -> dict[int, Asistencia]:
        """
        Carga las asistencias sin salida más recientes por trabajador.
        {trabajador_id: Asistencia}
        """
        asistencias = (
            db.query(Asistencia)
            .filter(
                Asistencia.salida_real.is_(None),
                Asistencia.deleted_at.is_(None)
            )
            .order_by(Asistencia.fecha.asc())
            .all()
        )
        # Quedarse con la más reciente por trabajador
        result: dict[int, Asistencia] = {}
        for a in asistencias:
            result[a.trabajador_id] = a  # el último sobrescribe (más reciente por orden asc)
        return result

    @staticmethod
    def cargar_asistencias_por_fecha(db: Session) -> dict[tuple, Asistencia]:
        """
        Carga todas las asistencias en un dict.
        {(trabajador_id, fecha): Asistencia}
        """
        asistencias = (
            db.query(Asistencia)
            .filter(Asistencia.deleted_at.is_(None))
            .all()
        )
        return {(a.trabajador_id, a.fecha): a for a in asistencias}

    @staticmethod
    def cargar_checadas_existentes(db: Session) -> dict[str, list]:
        """
        Carga (empleado → [datetimes]) de checadas ya resueltas: procesadas,
        duplicadas o ignoradas. Las ignoradas se incluyen para que, al reimportar
        el archivo acumulativo, esas checadas se salten en lugar de volver a
        intentarse (el admin ya decidió descartarlas).
        Excluye 'empleado_no_encontrado' para permitir reimportar cuando el
        trabajador finalmente es dado de alta.
        """
        from bisect import insort
        resultados = (
            db.query(
                RegistroChecadorRaw.numero_empleado_raw,
                RegistroChecadorRaw.fecha_hora
            )
            .filter(RegistroChecadorRaw.resultado.in_(['procesado', 'duplicado', 'ignorado']))
            .all()
        )
        index: dict[str, list] = {}
        for emp, fh in resultados:
            if emp not in index:
                index[emp] = []
            insort(index[emp], fh)
        return index

    @staticmethod
    def contar_ids_pendientes_por_importacion(db: Session) -> dict[int, int]:
        """
        Retorna {importacion_id: N} donde N es la cantidad de números de empleado
        distintos que siguen como 'empleado_no_encontrado' en esa importación.
        Solo incluye importaciones con al menos un pendiente.
        """
        from sqlalchemy import func
        resultados = (
            db.query(
                RegistroChecadorRaw.importacion_id,
                func.count(func.distinct(RegistroChecadorRaw.numero_empleado_raw)).label('cnt')
            )
            .filter(RegistroChecadorRaw.resultado == 'empleado_no_encontrado')
            .group_by(RegistroChecadorRaw.importacion_id)
            .all()
        )
        return {imp_id: cnt for imp_id, cnt in resultados}

    @staticmethod
    def cargar_no_encontrado_index(db: Session) -> set:
        """
        Retorna el conjunto de (numero_empleado_raw, fecha_hora) que están
        actualmente como 'empleado_no_encontrado'. Permite distinguir entre
        registros genuinamente nuevos y retries de trabajadores pendientes.
        """
        resultados = (
            db.query(
                RegistroChecadorRaw.numero_empleado_raw,
                RegistroChecadorRaw.fecha_hora
            )
            .filter(RegistroChecadorRaw.resultado == 'empleado_no_encontrado')
            .all()
        )
        return {(emp, fh) for emp, fh in resultados}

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

    @staticmethod
    def listar_historial(db: Session):
        total = db.query(func.count(ImportacionChecador.importacion_checador_id)).filter(ImportacionChecador.deleted_at.is_(None)).scalar()
        data = (
            db.query(ImportacionChecador)
            .filter(ImportacionChecador.deleted_at.is_(None))
            .order_by(ImportacionChecador.fecha_importacion.desc())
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
    def listar_raw_por_numero_no_encontrado(
        db: Session,
        numero_empleado_raw: str
    ) -> list[RegistroChecadorRaw]:
        """
        Todas las checadas de un ID que quedaron como 'empleado_no_encontrado'
        (en cualquier importación), para resolverlas en bloque.
        """
        return db.query(RegistroChecadorRaw).filter(
            RegistroChecadorRaw.numero_empleado_raw == numero_empleado_raw,
            RegistroChecadorRaw.resultado == 'empleado_no_encontrado'
        ).all()

    @staticmethod
    def actualizar_raw_resultado(
        db: Session,
        raw: RegistroChecadorRaw,
        resultado: str,
        asistencia_id: Optional[int] = None
    ) -> RegistroChecadorRaw:
        raw.resultado = resultado
        raw.asistencia_id = asistencia_id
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
        existente = ImportacionRepository.buscar_raw_no_encontrado(
            db, numero_empleado_raw, fecha_hora
        )
        if existente:
            return ImportacionRepository.actualizar_raw_resultado(
                db, existente, resultado, asistencia_id
            )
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
        return raw

    # ─────────────────────────────────────────
    # Asistencia
    # ─────────────────────────────────────────

    @staticmethod
    def crear_asistencia(
        db: Session,
        trabajador_id: int,
        fecha: datetime,
        turno: Optional[Turno] = None,
        entrada_real: Optional[datetime] = None,
        salida_real: Optional[datetime] = None
    ) -> Asistencia:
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
        return asistencia

    @staticmethod
    def actualizar_entrada(
        db: Session,
        asistencia: Asistencia,
        entrada_real: datetime,
        turno: Optional[Turno] = None
    ) -> Asistencia:
        asistencia.entrada_real = entrada_real
        if turno and turno.hora_entrada:
            mins = _minutos_tarde(entrada_real, turno.hora_entrada)
            tuvo_retardo, estado = _calcular_flags_entrada(mins)
            asistencia.tuvo_retardo = tuvo_retardo
            asistencia.estado = estado
        return asistencia

    @staticmethod
    def actualizar_salida_y_estado(
        db: Session,
        asistencia: Asistencia,
        salida_real: datetime,
        turno: Optional[Turno] = None
    ) -> Asistencia:
        asistencia.salida_real = salida_real
        if asistencia.estado != 'falta':
            asistencia.estado = 'puntual'
        if turno and turno.hora_salida:
            asistencia.salio_antes = 1 if salida_real.time() < turno.hora_salida else 0
        return asistencia
