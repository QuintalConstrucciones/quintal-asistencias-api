import time
from datetime import datetime
from sqlalchemy.orm import Session

from app.modules.importacion_checador.repository import ImportacionRepository
from app.modules.importacion_checador.utils import parsear_txt
from app.schemas.importacion_schema import (
    ImportacionResponse,
    ImportacionHistorialResponse,
    ImportacionHistorialItem,
    NoRegistradoItem,
    RegistroRawItem
)


class ImportacionService:

    @staticmethod
    def procesar_archivo(
        db: Session,
        contenido: str,
        ruta: str,
        importado_por: int
    ) -> ImportacionResponse:

        inicio = time.time()

        # 1. Parsear el TXT
        registros = parsear_txt(contenido)

        # 2. Cargar checadas ya existentes (procesado + duplicado)
        #    Los 'empleado_no_encontrado' se excluyen para reintento
        existentes = ImportacionRepository.obtener_checadas_existentes(db)

        # 3. Filtrar solo registros nuevos a procesar
        registros_nuevos = [
            r for r in registros
            if (r['numero_empleado_raw'], r['fecha_hora']) not in existentes
        ]

        # 4. Si no hay nada nuevo, no crear importacion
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

        # 5. Crear registro de importacion
        importacion = ImportacionRepository.crear_importacion(db, ruta, importado_por)

        # 6. Contadores y resultados
        procesados = 0
        duplicados = 0
        no_registrados = 0
        no_registrados_detalle: list[NoRegistradoItem] = []
        registros_resultado: list[RegistroRawItem] = []

        # Set para controlar duplicados dentro del lote actual
        lote_actual: set[tuple] = set()

        for reg in registros_nuevos:
            numero_empleado_raw = reg['numero_empleado_raw']
            fecha_hora = reg['fecha_hora']

            # ─── A. Verificar duplicado por checada repetida (<30s) ───────
            es_duplicado = ImportacionRepository.existe_checada_cercana(
                db, numero_empleado_raw, fecha_hora
            )
            if not es_duplicado:
                for emp, fh in lote_actual:
                    if emp == numero_empleado_raw:
                        if abs((fecha_hora - fh).total_seconds()) <= 30:
                            es_duplicado = True
                            break

            if es_duplicado:
                ImportacionRepository.crear_o_actualizar_raw(
                    db,
                    numero_registro=reg['numero_registro'],
                    numero_empleado_raw=numero_empleado_raw,
                    nombre_raw=reg['nombre_raw'],
                    tipo_asistencia=reg['tipo_asistencia'],
                    fecha_hora=fecha_hora,
                    resultado='duplicado',
                    importacion_id=importacion.importacion_checador_id
                )
                existentes.add((numero_empleado_raw, fecha_hora))
                lote_actual.add((numero_empleado_raw, fecha_hora))
                duplicados += 1
                registros_resultado.append(RegistroRawItem(
                    numero_empleado_raw=numero_empleado_raw,
                    nombre_raw=reg['nombre_raw'],
                    evento='IN' if reg['tipo_asistencia'] == 1 else 'OUT',
                    fecha_hora=fecha_hora,
                    resultado='duplicado'
                ))
                continue

            # ─── B. Buscar trabajador ──────────────────────────────────────
            trabajador = ImportacionRepository.buscar_trabajador(db, numero_empleado_raw)

            if not trabajador:
                ImportacionRepository.crear_o_actualizar_raw(
                    db,
                    numero_registro=reg['numero_registro'],
                    numero_empleado_raw=numero_empleado_raw,
                    nombre_raw=reg['nombre_raw'],
                    tipo_asistencia=reg['tipo_asistencia'],
                    fecha_hora=fecha_hora,
                    resultado='empleado_no_encontrado',
                    importacion_id=importacion.importacion_checador_id
                )
                existentes.add((numero_empleado_raw, fecha_hora))
                lote_actual.add((numero_empleado_raw, fecha_hora))
                no_registrados += 1

                if not any(n.numero_empleado_raw == numero_empleado_raw for n in no_registrados_detalle):
                    no_registrados_detalle.append(NoRegistradoItem(
                        numero_empleado_raw=numero_empleado_raw,
                        nombre_raw=reg['nombre_raw']
                    ))
                registros_resultado.append(RegistroRawItem(
                    numero_empleado_raw=numero_empleado_raw,
                    nombre_raw=reg['nombre_raw'],
                    evento='IN' if reg['tipo_asistencia'] == 1 else 'OUT',
                    fecha_hora=fecha_hora,
                    resultado='empleado_no_encontrado'
                ))
                continue

            # ─── C. Obtener turno del trabajador para ese dia ──────────────
            turno = ImportacionRepository.obtener_turno(
                db, trabajador.trabajador_id, fecha_hora
            )

            # Si es turno de descanso (hora_entrada = None), ignorar checada
            if turno and turno.hora_entrada is None:
                continue

            # ─── D. Crear o actualizar asistencia ─────────────────────────
            asistencia_id = None

            if reg['tipo_asistencia'] == 1:  # ENTRADA
                asistencia = ImportacionRepository.buscar_asistencia_por_fecha(
                    db, trabajador.trabajador_id, fecha_hora
                )
                if not asistencia:
                    # Nueva asistencia — calcula retardo y estado según política
                    asistencia = ImportacionRepository.crear_asistencia(
                        db,
                        trabajador_id=trabajador.trabajador_id,
                        fecha=fecha_hora,
                        turno=turno,
                        entrada_real=fecha_hora
                    )
                elif not asistencia.entrada_real:
                    # Asistencia existe sin entrada (solo tenía salida)
                    asistencia = ImportacionRepository.actualizar_entrada(
                        db, asistencia, fecha_hora, turno
                    )
                # Si ya tiene entrada → ignorar

                asistencia_id = asistencia.asistencia_id

            else:  # SALIDA (tipo == 2)
                # Buscar asistencia abierta más reciente (sin salida)
                # Maneja turno nocturno donde la salida puede ser del dia siguiente
                asistencia = ImportacionRepository.buscar_asistencia_abierta(
                    db, trabajador.trabajador_id, fecha_hora
                )
                if not asistencia:
                    # Caso raro: salida sin entrada previa
                    asistencia = ImportacionRepository.crear_asistencia(
                        db,
                        trabajador_id=trabajador.trabajador_id,
                        fecha=fecha_hora,
                        salida_real=fecha_hora
                    )
                else:
                    # Registrar salida — respeta 'falta' si ya fue marcada
                    asistencia = ImportacionRepository.actualizar_salida_y_estado(
                        db, asistencia, fecha_hora, turno
                    )

                asistencia_id = asistencia.asistencia_id

            # ─── E. Guardar registro raw ───────────────────────────────────
            ImportacionRepository.crear_o_actualizar_raw(
                db,
                numero_registro=reg['numero_registro'],
                numero_empleado_raw=numero_empleado_raw,
                nombre_raw=reg['nombre_raw'],
                tipo_asistencia=reg['tipo_asistencia'],
                fecha_hora=fecha_hora,
                resultado='procesado',
                importacion_id=importacion.importacion_checador_id,
                asistencia_id=asistencia_id
            )

            existentes.add((numero_empleado_raw, fecha_hora))
            lote_actual.add((numero_empleado_raw, fecha_hora))
            procesados += 1

            registros_resultado.append(RegistroRawItem(
                numero_empleado_raw=numero_empleado_raw,
                nombre_raw=reg['nombre_raw'],
                evento='IN' if reg['tipo_asistencia'] == 1 else 'OUT',
                fecha_hora=fecha_hora,
                resultado='procesado'
            ))

        # 7. Actualizar contadores y commitear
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
    def obtener_historial(db: Session, page: int = 1) -> ImportacionHistorialResponse:
        total, data = ImportacionRepository.listar_historial(db, page)
        items = [
            ImportacionHistorialItem(
                importacion_id=imp.importacion_checador_id,
                fecha_importacion=imp.fecha_importacion,
                ruta=imp.ruta,
                importado_por=imp.usuario.nombre if imp.usuario else 'Desconocido',
                registros_procesados=imp.registros_procesados,
                duplicados_descartados=imp.duplicados_descartados,
                no_registrados=imp.no_registrados,
                tiempo_proceso=imp.tiempo_proceso
            )
            for imp in data
        ]
        return ImportacionHistorialResponse(total=total, data=items)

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
                resultado=r.resultado or ''
            )
            for r in importacion.registros_raw
        ]

        return {
            "importacion_id": importacion.importacion_checador_id,
            "fecha_importacion": importacion.fecha_importacion,
            "ruta": importacion.ruta,
            "procesados": importacion.registros_procesados,
            "duplicados_descartados": importacion.duplicados_descartados,
            "no_registrados": importacion.no_registrados,
            "tiempo_proceso": importacion.tiempo_proceso,
            "registros": registros
        }
