from datetime import datetime
from typing import Optional


def parsear_txt(contenido: str) -> list[dict]:
    """
    Parsea el archivo AGLog.txt del reloj TIMEWORK A6W.

    Formato del archivo:
    No   Mchn  EnNo    Name         Mode  IOMd  DateTime
    0001  1     1      esteban      1     1     2026/04/21  15:44:18

    Columnas (separadas por tab):
    [0] No       → numero_registro
    [1] Mchn     → ignorado (ID del dispositivo)
    [2] EnNo     → numero_empleado_raw
    [3] Name     → nombre_raw
    [4] Mode     → ignorado (modo de verificación: huella/tarjeta/contraseña)
    [5] IOMd     → tipo_asistencia (0=entrada, 1=salida)
    [6] DateTime → fecha_hora (formato: YYYY/MM/DD  HH:MM:SS)
    """
    lineas = contenido.strip().split('\n')
    registros = []

    for linea in lineas[1:]:  # saltar header
        linea = linea.strip()
        if not linea:
            continue

        partes = linea.split('\t')
        if len(partes) < 7:
            continue

        try:
            numero_registro = partes[0].strip()
            numero_empleado_raw = partes[2].strip()
            nombre_raw = partes[3].strip() or None
            tipo_asistencia = int(partes[5].strip())
            fecha_hora_str = partes[6].strip()

            # Formato con doble espacio entre fecha y hora: "2026/04/21  15:44:18"
            fecha_hora = datetime.strptime(fecha_hora_str, '%Y/%m/%d  %H:%M:%S')

            if not numero_empleado_raw:
                continue

            if tipo_asistencia not in (0, 1):
                continue

            registros.append({
                'numero_registro': numero_registro,
                'numero_empleado_raw': numero_empleado_raw,
                'nombre_raw': nombre_raw,
                'tipo_asistencia': tipo_asistencia,
                'fecha_hora': fecha_hora
            })

        except (ValueError, IndexError):
            continue

    return registros


def obtener_dia_semana(fecha: datetime) -> int:
    """
    Convierte el día de la semana de Python (0=lun, 6=dom)
    al formato del sistema (0=dom, 1=lun, ..., 6=sab).
    """
    # Python: Monday=0, Sunday=6
    # Sistema: Sunday=0, Monday=1, ..., Saturday=6
    python_dia = fecha.weekday()  # 0=lun ... 6=dom
    if python_dia == 6:
        return 0  # domingo
    return python_dia + 1  # lunes=1, martes=2, ..., sabado=6
