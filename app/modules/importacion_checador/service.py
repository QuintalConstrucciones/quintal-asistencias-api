import time
from bisect import bisect_left, insort
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session

from app.models.turno_model import Turno
from app.models.asistencia_model import Asistencia
from app.modules.importacion_checador.repository import (
    ImportacionRepository,
    _minutos_tarde,
    _calcular_flags_entrada
)
from app.modules.importacion_checador.utils import parsear_txt, obtener_dia_semana
from app.utils.timezone import to_cdmx
from app.schemas.importacion_schema import (
    ImportacionResponse,
    ImportacionHistorialResponse,
    ImportacionHistorialItem,
    IgnorarNoRegistradoResponse,
    NoRegistradoItem,
    RegistroRawItem
)


def _obtener_turno_cache(
    trabajador_id: int,
    fecha: datetime,
    tds_por_trabajador: dict,
    turnos_dict: dict
):
    """
    Obtiene el turno del trabajador desde caché en memoria.
    Sin queries a la BD — O(k) donde k = registros del trabajador en turno_dia_semana.
    Prioridad: excepcion del dia > default.
    """
    dia_semana = obtener_dia_semana(fecha)
    fecha_date = fecha.date()
    tds_list = tds_por_trabajador.get(trabajador_id, [])

    excepcion = None
    default = None

    for tds in tds_list:
        if tds.fecha_inicio > fecha_date:
            continue
        if tds.fecha_fin is not None and tds.fecha_fin < fecha_date:
            continue
        if tds.es_default == 0 and tds.dia_semana == dia_semana:
            excepcion = tds
        elif tds.es_default == 1:
            default = tds

    turno_id = (excepcion or default)
    if not turno_id:
        return None
    return turnos_dict.get(turno_id.turno_id)



class ImportacionService:

    @staticmethod
    def procesar_archivo(
        db: Session,
        contenido: str,
        ruta: str,
        importado_por: int
    ) -> ImportacionResponse:

        inicio = time.time()

        # ─── 1. Parsear el TXT ────────────────────────────────────────────
        registros = parsear_txt(contenido)

        # ─── 2. Cargar todo en memoria (pocas queries grandes) ────────────
        checadas_index = ImportacionRepository.cargar_checadas_existentes(db)
        no_encontrado_index = ImportacionRepository.cargar_no_encontrado_index(db)
        trabajadores_cache = ImportacionRepository.cargar_trabajadores(db)
        turnos_dict, tds_por_trabajador = ImportacionRepository.cargar_config_turnos(db)
        asistencias_por_fecha = ImportacionRepository.cargar_asistencias_por_fecha(db)
        asistencias_abiertas = ImportacionRepository.cargar_asistencias_abiertas(db)

        # ─── 3. Filtrar registros nuevos ──────────────────────────────────
        # registros_nuevos: timestamps no vistos aún como procesado/duplicado/ignorado
        # registros_a_procesar: excluye retries de trabajadores que siguen sin registrar
        #   (evita crear un import vacío al reimportar con pendientes sin resolver)
        registros_nuevos = [
            r for r in registros
            if fecha_hora_no_existe(r['numero_empleado_raw'], r['fecha_hora'], checadas_index)
        ]
        registros_a_procesar = [
            r for r in registros_nuevos
            if not (
                (r['numero_empleado_raw'], r['fecha_hora']) in no_encontrado_index
                and not trabajadores_cache.get(r['numero_empleado_raw'])
            )
        ]

        if not registros_a_procesar:
            return ImportacionResponse(
                importacion_id=0,
                procesados=0,
                duplicados_descartados=0,
                no_registrados=0,
                tiempo_proceso=round(time.time() - inicio, 2),
                no_registrados_detalle=[],
                registros=[]
            )

        # ─── 4. Crear registro de importación ─────────────────────────────
        importacion = ImportacionRepository.crear_importacion(db, ruta, importado_por)
        db.flush()

        # ─── 5. Procesar registros ────────────────────────────────────────
        procesados = 0
        duplicados = 0
        no_registrados = 0
        no_registrados_detalle: list[NoRegistradoItem] = []
        registros_resultado: list[RegistroRawItem] = []

        for reg in registros_a_procesar:
            numero_empleado_raw = reg['numero_empleado_raw']
            fecha_hora = reg['fecha_hora']
            evento = 'IN' if reg['tipo_asistencia'] == 0 else 'OUT'

            # ─── A. Buscar trabajador en caché ────────────────────────────
            trabajador = trabajadores_cache.get(numero_empleado_raw)

            if not trabajador:
                ImportacionRepository.crear_o_actualizar_raw(
                    db, reg['numero_registro'], numero_empleado_raw,
                    reg['nombre_raw'], reg['tipo_asistencia'], fecha_hora,
                    'empleado_no_encontrado', importacion.importacion_checador_id
                )
                no_registrados += 1
                if not any(n.numero_empleado_raw == numero_empleado_raw for n in no_registrados_detalle):
                    no_registrados_detalle.append(NoRegistradoItem(
                        numero_empleado_raw=numero_empleado_raw,
                        nombre_raw=reg['nombre_raw']
                    ))
                registros_resultado.append(RegistroRawItem(
                    numero_empleado_raw=numero_empleado_raw,
                    nombre_raw=reg['nombre_raw'],
                    evento=evento, fecha_hora=fecha_hora, resultado='empleado_no_encontrado'
                ))
                continue

            # ─── B. Obtener turno desde caché ─────────────────────────────
            turno = _obtener_turno_cache(
                trabajador.trabajador_id, fecha_hora,
                tds_por_trabajador, turnos_dict
            )

            if turno and turno.hora_entrada is None:
                insort(checadas_index.setdefault(numero_empleado_raw, []), fecha_hora)
                continue

            # ─── C. Detectar duplicado por tipo/día ───────────────────────
            # Por trabajador y día solo se acepta una entrada y una salida.
            # El primer registro de cada tipo es válido; los siguientes se descartan.
            key_dia = (trabajador.trabajador_id, fecha_hora.date())
            es_duplicado = False

            if reg['tipo_asistencia'] == 0:  # ENTRADA
                asistencia_dia = asistencias_por_fecha.get(key_dia)
                if asistencia_dia and asistencia_dia.entrada_real:
                    es_duplicado = True
            else:  # SALIDA
                # Solo es duplicado si no hay asistencia abierta esperando salida
                asistencia_abierta = asistencias_abiertas.get(trabajador.trabajador_id)
                limite = (fecha_hora - timedelta(days=2)).date()
                if not (asistencia_abierta and asistencia_abierta.fecha >= limite):
                    asistencia_dia = asistencias_por_fecha.get(key_dia)
                    if asistencia_dia and asistencia_dia.salida_real:
                        es_duplicado = True

            if es_duplicado:
                ImportacionRepository.crear_o_actualizar_raw(
                    db, reg['numero_registro'], numero_empleado_raw,
                    reg['nombre_raw'], reg['tipo_asistencia'], fecha_hora,
                    'duplicado', importacion.importacion_checador_id
                )
                insort(checadas_index.setdefault(numero_empleado_raw, []), fecha_hora)
                duplicados += 1
                registros_resultado.append(RegistroRawItem(
                    numero_empleado_raw=numero_empleado_raw,
                    nombre_raw=reg['nombre_raw'],
                    evento=evento, fecha_hora=fecha_hora, resultado='duplicado'
                ))
                continue

            # ─── D. Crear o actualizar asistencia ─────────────────────────
            asistencia_id = None

            if reg['tipo_asistencia'] == 0:  # ENTRADA
                asistencia = asistencias_por_fecha.get(key_dia)

                if not asistencia:
                    asistencia = ImportacionRepository.crear_asistencia(
                        db,
                        trabajador_id=trabajador.trabajador_id,
                        fecha=fecha_hora, turno=turno, entrada_real=fecha_hora
                    )
                    db.flush()
                    asistencias_por_fecha[key_dia] = asistencia
                    asistencias_abiertas[trabajador.trabajador_id] = asistencia
                elif not asistencia.entrada_real:
                    asistencia = ImportacionRepository.actualizar_entrada(
                        db, asistencia, fecha_hora, turno
                    )

                asistencia_id = asistencia.asistencia_id

            else:  # SALIDA
                asistencia_abierta = asistencias_abiertas.get(trabajador.trabajador_id)
                limite = (fecha_hora - timedelta(days=2)).date()

                if asistencia_abierta and asistencia_abierta.fecha >= limite:
                    asistencia = ImportacionRepository.actualizar_salida_y_estado(
                        db, asistencia_abierta, fecha_hora, turno
                    )
                    del asistencias_abiertas[trabajador.trabajador_id]
                    asistencias_por_fecha[(trabajador.trabajador_id, asistencia.fecha)] = asistencia
                else:
                    asistencia_dia = asistencias_por_fecha.get(key_dia)
                    if asistencia_dia:
                        asistencia = asistencia_dia
                    else:
                        # Salida sin entrada previa
                        asistencia = ImportacionRepository.crear_asistencia(
                            db,
                            trabajador_id=trabajador.trabajador_id,
                            fecha=fecha_hora, salida_real=fecha_hora
                        )
                        db.flush()
                        asistencias_por_fecha[key_dia] = asistencia

                asistencia_id = asistencia.asistencia_id

            # ─── E. Guardar raw ───────────────────────────────────────────
            ImportacionRepository.crear_o_actualizar_raw(
                db, reg['numero_registro'], numero_empleado_raw,
                reg['nombre_raw'], reg['tipo_asistencia'], fecha_hora,
                'procesado', importacion.importacion_checador_id, asistencia_id
            )
            insort(checadas_index.setdefault(numero_empleado_raw, []), fecha_hora)
            procesados += 1
            registros_resultado.append(RegistroRawItem(
                numero_empleado_raw=numero_empleado_raw,
                nombre_raw=reg['nombre_raw'],
                evento=evento, fecha_hora=fecha_hora, resultado='procesado',
                asistencia_estado=asistencia.estado if asistencia else None,
                tuvo_retardo=asistencia.tuvo_retardo if asistencia else None
            ))

        # ─── 6. Un solo commit al final ───────────────────────────────────
        tiempo_proceso = round(time.time() - inicio, 2)
        ImportacionRepository.actualizar_contadores(
            db, importacion, procesados, duplicados, no_registrados, tiempo_proceso
        )
        db.commit()

        return ImportacionResponse(
            importacion_id=importacion.importacion_checador_id,
            procesados=procesados,
            duplicados_descartados=duplicados,
            no_registrados=no_registrados,
            tiempo_proceso=tiempo_proceso,
            no_registrados_detalle=no_registrados_detalle,
            registros=registros_resultado
        )

    @staticmethod
    def ignorar_no_registrado(
        db: Session,
        importacion_id: int,
        numero_empleado_raw: str
    ) -> IgnorarNoRegistradoResponse:
        """
        Descarta las checadas de un ID que no corresponde a ningún trabajador.
        Marca sus registros raw como 'ignorado' (queda en bitácora) y ajusta el
        contador de no registrados de la importación.
        """
        from fastapi import HTTPException

        registros = ImportacionRepository.listar_raw_por_numero_no_encontrado(
            db, numero_empleado_raw
        )
        if not registros:
            raise HTTPException(
                status_code=404,
                detail="No hay checadas sin registrar para ese ID"
            )

        en_esta_importacion = sum(
            1 for r in registros if r.importacion_id == importacion_id
        )
        for r in registros:
            r.resultado = 'ignorado'

        importacion = ImportacionRepository.obtener_por_id(db, importacion_id)
        if importacion:
            importacion.no_registrados = max(
                0, importacion.no_registrados - en_esta_importacion
            )

        db.commit()

        return IgnorarNoRegistradoResponse(
            numero_empleado_raw=numero_empleado_raw,
            checadas_ignoradas=len(registros),
            no_registrados_restantes=importacion.no_registrados if importacion else 0
        )

    @staticmethod
    def reprocesar_no_encontrados(
        db: Session,
        trabajador_id: int,
        numero_empleado: str
    ) -> None:
        """
        Procesa retroactivamente las checadas raw de un número de empleado que
        quedaron como 'empleado_no_encontrado' porque el trabajador no existía.
        Se llama justo después de crear un nuevo trabajador.
        """
        pendientes = ImportacionRepository.listar_raw_por_numero_no_encontrado(db, numero_empleado)
        if not pendientes:
            return

        turnos_dict, tds_por_trabajador = ImportacionRepository.cargar_config_turnos(db)

        asistencias = (
            db.query(Asistencia)
            .filter(Asistencia.trabajador_id == trabajador_id, Asistencia.deleted_at.is_(None))
            .all()
        )
        asistencias_por_fecha: dict[tuple, Asistencia] = {
            (trabajador_id, a.fecha): a for a in asistencias
        }
        asistencias_abiertas: dict[int, Asistencia] = {}
        for a in sorted(asistencias, key=lambda x: x.fecha):
            if a.salida_real is None:
                asistencias_abiertas[trabajador_id] = a

        pendientes.sort(key=lambda r: r.fecha_hora)
        # {imp_id: [resueltos, procesados]}
        # resueltos: todos los raw resueltos (procesado + ignorado) → decrementa no_registrados
        # procesados: solo los que generan asistencia → incrementa registros_procesados
        importaciones_afectadas: dict[int, list] = {}

        for raw in pendientes:
            fecha_hora = raw.fecha_hora
            key_dia = (trabajador_id, fecha_hora.date())
            turno = _obtener_turno_cache(trabajador_id, fecha_hora, tds_por_trabajador, turnos_dict)

            if turno and turno.hora_entrada is None:
                raw.resultado = 'ignorado'
                entry = importaciones_afectadas.setdefault(raw.importacion_id, [0, 0])
                entry[0] += 1  # resuelto
                continue

            asistencia_id = None

            if raw.tipo_asistencia == 0:  # ENTRADA
                asistencia_existente = asistencias_por_fecha.get(key_dia)
                if not asistencia_existente:
                    asistencia = ImportacionRepository.crear_asistencia(
                        db, trabajador_id=trabajador_id,
                        fecha=fecha_hora, turno=turno, entrada_real=fecha_hora
                    )
                    db.flush()
                    asistencias_por_fecha[key_dia] = asistencia
                    asistencias_abiertas[trabajador_id] = asistencia
                elif not asistencia_existente.entrada_real:
                    asistencia = ImportacionRepository.actualizar_entrada(
                        db, asistencia_existente, fecha_hora, turno
                    )
                else:
                    asistencia = asistencia_existente
                asistencia_id = asistencia.asistencia_id

            else:  # SALIDA
                asistencia_abierta = asistencias_abiertas.get(trabajador_id)
                limite = (fecha_hora - timedelta(days=2)).date()

                if asistencia_abierta and asistencia_abierta.fecha >= limite:
                    asistencia = ImportacionRepository.actualizar_salida_y_estado(
                        db, asistencia_abierta, fecha_hora, turno
                    )
                    asistencias_abiertas.pop(trabajador_id, None)
                    asistencias_por_fecha[(trabajador_id, asistencia.fecha)] = asistencia
                else:
                    asistencia_dia = asistencias_por_fecha.get(key_dia)
                    if asistencia_dia:
                        asistencia = asistencia_dia
                    else:
                        asistencia = ImportacionRepository.crear_asistencia(
                            db, trabajador_id=trabajador_id,
                            fecha=fecha_hora, salida_real=fecha_hora
                        )
                        db.flush()
                        asistencias_por_fecha[key_dia] = asistencia
                asistencia_id = asistencia.asistencia_id

            raw.resultado = 'procesado'
            raw.asistencia_id = asistencia_id
            entry = importaciones_afectadas.setdefault(raw.importacion_id, [0, 0])
            entry[0] += 1  # resuelto
            entry[1] += 1  # procesado

        for imp_id, (resueltos, procesados) in importaciones_afectadas.items():
            importacion = ImportacionRepository.obtener_por_id(db, imp_id)
            if importacion:
                importacion.no_registrados = max(0, importacion.no_registrados - resueltos)
                importacion.registros_procesados += procesados

        db.commit()

    @staticmethod
    def obtener_historial(db: Session) -> ImportacionHistorialResponse:
        total, data = ImportacionRepository.listar_historial(db)
        pendientes_por_import = ImportacionRepository.contar_ids_pendientes_por_importacion(db)
        items = [
            ImportacionHistorialItem(
                id=imp.importacion_checador_id,
                fecha_importacion=to_cdmx(imp.fecha_importacion).strftime("%Y-%m-%d %H:%M:%S"),
                ruta=imp.ruta,
                importado_por=imp.usuario.nombre if imp.usuario else 'Desconocido',
                registros_procesados=imp.registros_procesados,
                ids_no_registrados=pendientes_por_import.get(imp.importacion_checador_id, 0)
            )
            for imp in data
        ]
        return ImportacionHistorialResponse(
            total=total,
            page=1,
            per_page=10,
            data=items
        )

    @staticmethod
    def obtener_detalle(db: Session, importacion_id: int) -> dict:
        importacion = ImportacionRepository.obtener_por_id(db, importacion_id)
        if not importacion:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Importación no encontrada")

        registros = [
            RegistroRawItem(
                numero_empleado_raw=r.numero_empleado_raw,
                nombre_raw=r.nombre_raw,
                evento='IN' if r.tipo_asistencia == 0 else 'OUT',
                fecha_hora=r.fecha_hora,
                resultado=r.resultado or '',
                asistencia_estado=r.asistencia.estado if r.asistencia else None,
                tuvo_retardo=r.asistencia.tuvo_retardo if r.asistencia else None
            )
            for r in importacion.registros_raw
        ]

        return {
            "importacion_id": importacion.importacion_checador_id,
            "fecha_importacion": to_cdmx(importacion.fecha_importacion),
            "ruta": importacion.ruta,
            "procesados": importacion.registros_procesados,
            "duplicados_descartados": importacion.duplicados_descartados,
            "no_registrados": importacion.no_registrados,
            "tiempo_proceso": importacion.tiempo_proceso,
            "registros": registros
        }


def fecha_hora_no_existe(empleado: str, fecha_hora: datetime, index: dict[str, list]) -> bool:
    """Verifica si la combinación empleado+fecha_hora ya existe en el índice."""
    tiempos = index.get(empleado, [])
    idx = bisect_left(tiempos, fecha_hora)
    return not (idx < len(tiempos) and tiempos[idx] == fecha_hora)
