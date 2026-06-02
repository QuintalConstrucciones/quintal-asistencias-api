from sqlalchemy.orm import Session
from app.modules.importacion_checador.repository import ImportacionChecadorRepository
from app.modules.registro_checador_raw.repository import RegistroChecadorRawRepository
from app.schemas.importacion_checador_schema import ImportacionChecadorResponse
from datetime import datetime
import time
from app.modules.asistencia.service import AsistenciaService

class ImportacionChecadorService:
    @staticmethod
    def upload_file(db: Session, nombre_archivo: str, contenido_archivo: str, importado_por: int) -> ImportacionChecadorResponse:
        inicio = time.perf_counter()
        # 1. Crear registro de importación
        importacion = ImportacionChecadorRepository.create(
            db=db,
            nombre_archivo=nombre_archivo,
            contenido_archivo=contenido_archivo,
            importado_por=importado_por,
        )

        # 2. Procesar líneas del archivo y crear registros raw
        # Formato del checador (separado por tabs):
        # No    Mchn    EnNo    Name    Mode    IOMd    DateTime
        lines = contenido_archivo.splitlines()
        print(f"[DEBUG] Total líneas en archivo: {len(lines)}")
        print(f"[DEBUG] importacion_checador_id: {importacion.importacion_checador_id}")
        raw_count = 0

        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue

            # Separar por tabuladores
            parts = [p.strip() for p in line.split('\t')]
            print(f"[DEBUG] Línea {i}: {len(parts)} partes: {parts}")

            # Ignorar header (primera línea) o líneas con menos de 7 columnas
            if i == 0 or len(parts) < 7:
                print(f"[DEBUG] Línea {i}: header o columnas insuficientes, se omite")
                continue

            # Mapeo de columnas del checador:
            # [0]=No, [1]=Mchn, [2]=EnNo, [3]=Name, [4]=Mode, [5]=IOMd, [6]=DateTime
            numero_registro = parts[0]              # No
            numero_empleado_raw = parts[2]           # EnNo
            nombre_raw = parts[3]                    # Name
            tipo_asistencia = int(parts[5])          # IOMd (1=entrada, 2=salida)
            fecha_str = parts[6]                     # DateTime

            # Parse datetime - formato: "2026/04/21  07:08:17" (puede tener espacios extra)
            fecha_str = ' '.join(fecha_str.split())  # normalizar espacios múltiples a uno solo
            try:
                fecha_hora = datetime.strptime(fecha_str, "%Y/%m/%d %H:%M:%S")
            except ValueError:
                try:
                    fecha_hora = datetime.fromisoformat(fecha_str)
                except Exception:
                    print(f"[DEBUG] Línea {i}: fecha '{fecha_str}' no se pudo parsear, se omite")
                    continue

            # Obtener el primer registro del mismo empleado y tipo dentro de la misma importación
            primer_reg = RegistroChecadorRawRepository.get_first_by_employee_and_type(
                db=db,
                importacion_id=importacion.importacion_checador_id,
                numero_empleado_raw=numero_empleado_raw,
                tipo_asistencia=tipo_asistencia,
            )

            if primer_reg is None:
                procesado = 0
                resultado = "procesado"
            else:
                delta_seconds = abs((fecha_hora - primer_reg.fecha_hora).total_seconds())
                if delta_seconds <= 60:
                    procesado = 1
                else:
                    procesado = 2
                resultado = "duplicado"

            print(f"[DEBUG] Línea {i}: Creando raw -> emp={numero_empleado_raw}, nombre={nombre_raw}, tipo={tipo_asistencia}, procesado={procesado}, resultado={resultado}")

            try:
                RegistroChecadorRawRepository.create(
                    db=db,
                    numero_registro=numero_registro,
                    numero_empleado_raw=numero_empleado_raw,
                    nombre_raw=nombre_raw,
                    tipo_asistencia=tipo_asistencia,
                    fecha_hora=fecha_hora,
                    importacion_id=importacion.importacion_checador_id,
                    asistencias_id=None,
                    procesado=procesado,
                    resultado=resultado,
                )
                raw_count += 1
            except Exception as e:
                print(f"[DEBUG] Línea {i}: ERROR al crear raw: {e}")

        print(f"[DEBUG] Total registros raw creados: {raw_count}")
        # 3. Generar asistencias y faltas a partir de los raw procesados
        resumen = AsistenciaService.generar_desde_importacion(
            db=db,
            importacion_id=importacion.importacion_checador_id,
        )

        # 4. Actualizar contadores de la importación
        importacion.registros_procesados = resumen["asistencias_creadas"]
        importacion.duplicados_descartados = resumen["duplicados"]
        importacion.no_registrados = resumen["empleados_no_encontrados"]
        importacion.tiempo_proceso = round(time.perf_counter() - inicio, 4)
        db.flush()

        # 5. Commit único de toda la transacción (raws + asistencias + contadores)
        db.commit()
        db.refresh(importacion)
        return ImportacionChecadorResponse.model_validate(importacion)