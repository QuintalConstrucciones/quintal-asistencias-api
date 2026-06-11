import time
from bisect import bisect_left, insort
from datetime import datetime, date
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


def _tiene_checada_cercana(
    empleado: str,
    fecha_hora: datetime,
    index: dict[str, list],
    segundos: int = 30
) -> bool:
    """
    Verifica proximidad de 30s usando búsqueda binaria sobre lista ordenada.
    O(log n) vs O(1) DB query, pero sin latencia de red.
    """
    tiempos = index.get(empleado, [])
    if not tiempos:
        return False

    idx = bisect_left(tiempos, fecha_hora)
    for i in [idx - 1, idx]:
        if 0 <= i < len(tiempos):
            if abs((fecha_hora - tiempos[i]).total_seconds()) <= segundos:
                return True
    return False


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
        trabajadores_cache = ImportacionRepository.cargar_trabajadores(db)
        turnos_dict, tds_por_trabajador = ImportacionRepository.cargar_config_turnos(db)
        asistencias_por_fecha = ImportacionRepository.cargar_asistencias_por_fecha(db)
        asistencias_abiertas = ImportacionRepository.cargar_asistencias_abiertas(db)

        # ─── 3. Filtrar registros nuevos ──────────────────────────────────
        registros_nuevos = [
            r for r in registros
            if fecha_hora_no_existe(r['numero_empleado_raw'], r['fecha_hora'], checadas_index)
        ]

        if not registros_nuevos:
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

        for reg in registros_nuevos:
            numero_empleado_raw = reg['numero_empleado_raw']
            fecha_hora = reg['fecha_hora']
            evento = 'IN' if reg['tipo_asistencia'] == 1 else 'OUT'

            # ─── A. Duplicado por checada repetida (<30s) ─────────────────
            if _tiene_checada_cercana(numero_empleado_raw, fecha_hora, checadas_index):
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

            # ─── B. Buscar trabajador en caché ────────────────────────────
            trabajador = trabajadores_cache.get(numero_empleado_raw)

            if not trabajador:
                ImportacionRepository.crear_o_actualizar_raw(
                    db, reg['numero_registro'], numero_empleado_raw,
                    reg['nombre_raw'], reg['tipo_asistencia'], fecha_hora,
                    'empleado_no_encontrado', importacion.importacion_checador_id
                )
                # No agregar a checadas_index para permitir reintento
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

            # ─── C. Obtener turno desde caché ─────────────────────────────
            turno = _obtener_turno_cache(
                trabajador.trabajador_id, fecha_hora,
                tds_por_trabajador, turnos_dict
            )

            # Si es turno de descanso, ignorar checada
            if turno and turno.hora_entrada is None:
                insort(checadas_index.setdefault(numero_empleado_raw, []), fecha_hora)
                continue

            # ─── D. Crear o actualizar asistencia ─────────────────────────
            asistencia_id = None

            if reg['tipo_asistencia'] == 1:  # ENTRADA
                key = (trabajador.trabajador_id, fecha_hora.date())
                asistencia = asistencias_por_fecha.get(key)

                if not asistencia:
                    asistencia = ImportacionRepository.crear_asistencia(
                        db,
                        trabajador_id=trabajador.trabajador_id,
                        fecha=fecha_hora, turno=turno, entrada_real=fecha_hora
                    )
                    db.flush()
                    asistencias_por_fecha[key] = asistencia
                    asistencias_abiertas[trabajador.trabajador_id] = asistencia
                elif not asistencia.entrada_real:
                    asistencia = ImportacionRepository.actualizar_entrada(
                        db, asistencia, fecha_hora, turno
                    )

                asistencia_id = asistencia.asistencia_id

            else:  # SALIDA
                # Buscar asistencia abierta en caché (límite 2 días)
                asistencia_abierta = asistencias_abiertas.get(trabajador.trabajador_id)
                limite = (fecha_hora - __import__('datetime').timedelta(days=2)).date()

                if asistencia_abierta and asistencia_abierta.fecha >= limite:
                    asistencia = ImportacionRepository.actualizar_salida_y_estado(
                        db, asistencia_abierta, fecha_hora, turno
                    )
                    # Ya no está abierta
                    del asistencias_abiertas[trabajador.trabajador_id]
                    asistencias_por_fecha[(trabajador.trabajador_id, asistencia.fecha)] = asistencia
                else:
                    key = (trabajador.trabajador_id, fecha_hora.date())
                    asistencia_del_dia = asistencias_por_fecha.get(key)
                    if asistencia_del_dia:
                        # Ya existe cerrada para ese día — ignorar salida extra
                        asistencia = asistencia_del_dia
                    else:
                        # Caso raro: salida sin entrada previa
                        asistencia = ImportacionRepository.crear_asistencia(
                            db,
                            trabajador_id=trabajador.trabajador_id,
                            fecha=fecha_hora, salida_real=fecha_hora
                        )
                        db.flush()
                        asistencias_por_fecha[key] = asistencia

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
    def obtener_historial(db: Session) -> ImportacionHistorialResponse:
        total, data = ImportacionRepository.listar_historial(db)
        items = [
            ImportacionHistorialItem(
                id=imp.importacion_checador_id,
                fecha_importacion=to_cdmx(imp.fecha_importacion).strftime("%Y-%m-%d %H:%M:%S"),
                ruta=imp.ruta,
                importado_por=imp.usuario.nombre if imp.usuario else 'Desconocido',
                registros_procesados=imp.registros_procesados,
                errores=imp.no_registrados,
                estado="completado"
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
                evento='IN' if r.tipo_asistencia == 1 else 'OUT',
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
