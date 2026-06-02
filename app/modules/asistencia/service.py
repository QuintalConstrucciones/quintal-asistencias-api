# app/modules/asistencia/service.py
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from collections import defaultdict
from app.modules.asistencia.repository import AsistenciaRepository, TURNO_DESCANSO_ID
from app.modules.registro_checador_raw.repository import RegistroChecadorRawRepository

RETARDO_MINUTOS = 15

class AsistenciaService:
    @staticmethod
    def generar_desde_importacion(db: Session, importacion_id: int) -> dict:
        repo = AsistenciaRepository
        raws = RegistroChecadorRawRepository.get_by_importacion(db, importacion_id)

        # ---- Fase A: asistencias a partir de los raw "procesado" ----
        grupos: dict[tuple[str, "date"], list] = defaultdict(list)
        for r in raws:
            if r.resultado == "procesado":
                grupos[(r.numero_empleado_raw, r.fecha_hora.date())].append(r)

        asistencias_creadas = 0
        empleados_no_encontrados: set[str] = set()
        fechas: set = set()

        for (numero_emp, fecha), regs in grupos.items():
            fechas.add(fecha)

            trabajador = repo.get_trabajador_by_numero(db, numero_emp)
            if trabajador is None:
                for r in regs:
                    r.resultado = "empleado_no_encontrado"
                    r.procesado = 2
                empleados_no_encontrados.add(numero_emp)
                db.flush()
                continue

            # Idempotencia: si ya existe asistencia de ese día, el segundo se cancela
            if repo.exists(db, trabajador.trabajador_id, fecha):
                continue

            entradas = [r for r in regs if r.tipo_asistencia == 1]
            salidas = [r for r in regs if r.tipo_asistencia == 2]
            entrada_raw = min(entradas, key=lambda r: r.fecha_hora) if entradas else None
            salida_raw = max(salidas, key=lambda r: r.fecha_hora) if salidas else None
            entrada_real = entrada_raw.fecha_hora if entrada_raw else None
            salida_real = salida_raw.fecha_hora if salida_raw else None

            turno = repo.resolver_turno(db, trabajador.trabajador_id, fecha)
            es_laboral = (
                turno is not None
                and turno.turno_id != TURNO_DESCANSO_ID
                and (turno.nombre or "").strip().lower() != "descanso"
            )

            tuvo_retardo = 0
            salio_antes = 0
            if es_laboral:
                if entrada_real is not None:
                    limite = datetime.combine(fecha, turno.hora_entrada) + timedelta(minutes=RETARDO_MINUTOS)
                    if entrada_real >= limite:
                        tuvo_retardo = 1
                if salida_real is not None:
                    salida_prog = datetime.combine(fecha, turno.hora_salida)
                    if salida_real < salida_prog:  # sin tolerancia
                        salio_antes = 1

            # Estado
            if entrada_real is not None and salida_real is not None:
                estado = "puntual" if (not tuvo_retardo and not salio_antes) else "incompleta"
            else:
                estado = "incompleta"  # solo un ponche

            asistencia = repo.create(
                db,
                trabajador_id=trabajador.trabajador_id,
                fecha=fecha,
                entrada_real=entrada_real,
                salida_real=salida_real,
                estado=estado,
                tuvo_retardo=tuvo_retardo,
                salio_antes=salio_antes,
            )
            asistencias_creadas += 1

            for r in (entrada_raw, salida_raw):
                if r is not None:
                    r.asistencia_id = asistencia.asistencia_id
                    r.procesado = 1
            db.flush()

        # ---- Fase B: faltas (trabajadores activos con turno laboral que no asistieron) ----
        faltas_creadas = 0
        activos = repo.get_trabajadores_activos(db)
        for fecha in fechas:
            for trabajador in activos:
                if repo.exists(db, trabajador.trabajador_id, fecha):
                    continue
                turno = repo.resolver_turno(db, trabajador.trabajador_id, fecha)
                if turno is None:
                    continue  # sin turno asignado ese día -> sin obligación
                if turno.turno_id == TURNO_DESCANSO_ID or (turno.nombre or "").strip().lower() == "descanso":
                    continue  # día de descanso -> no se genera nada
                repo.create(
                    db,
                    trabajador_id=trabajador.trabajador_id,
                    fecha=fecha,
                    entrada_real=None,
                    salida_real=None,
                    estado="falta",
                    tuvo_retardo=0,
                    salio_antes=0,
                )
                faltas_creadas += 1
        db.flush()

        duplicados = sum(1 for r in raws if r.resultado == "duplicado")
        return {
            "asistencias_creadas": asistencias_creadas,
            "faltas_creadas": faltas_creadas,
            "duplicados": duplicados,
            "empleados_no_encontrados": len(empleados_no_encontrados),
        }