from sqlalchemy.orm import Session
from datetime import date
from typing import Optional
from fastapi import HTTPException, status
from app.modules.asistencia.repository import AsistenciaRepository

from app.schemas.asistencia_schema import (
    AsistenciaDiariaResponse,
    AsistenciaDiariaItem,
    ActividadResponse,
)
from app.schemas.reporte_schema import DailyReportResponse  


class AsistenciaService:
    @staticmethod
    def get_asistencia_diaria(
        db: Session,
        fecha_consulta: Optional[date],
        page: int,
        per_page: int,
        estado: str = "todos",
        categoria: str = "todas",
        buscar: str = ""
    ) -> AsistenciaDiariaResponse:
        """
        Consulta y estructura la información de asistencia diaria de los trabajadores
        aplicando los filtros de paginación, fecha, estado, categoría y término de búsqueda.
        """
        if not fecha_consulta:
            fecha_consulta = date.today()

        # Obtener los datos filtrados y paginados
        resultados, total = AsistenciaRepository.get_trabajadores_con_asistencia(
            db,
            fecha_consulta=fecha_consulta,
            page=page,
            per_page=per_page,
            estado=estado,
            categoria=categoria,
            buscar=buscar
        )

        data_items = []
        for trabajador, asistencia in resultados:
            # 1. Obtener horario formateado si existe un turno asignado
            turno = AsistenciaRepository.get_turno_for_trabajador(db, trabajador.trabajador_id, fecha_consulta)
            horario = None
            if turno:
                horario = f"{turno.hora_entrada.strftime('%H:%M')} - {turno.hora_salida.strftime('%H:%M')}"

            # 2. Formatear entrada y salida reales y mapear campos de asistencia
            entrada_real = asistencia.entrada_real.strftime("%H:%M") if asistencia.entrada_real else None
            salida_real = asistencia.salida_real.strftime("%H:%M") if asistencia.salida_real else None
            estado_item = asistencia.estado
            tuvo_retardo = asistencia.tuvo_retardo
            salio_antes = asistencia.salio_antes

            # 3. Construir nombre completo (nombre + apellidos)
            apellidos = []
            if trabajador.apellido_paterno:
                apellidos.append(trabajador.apellido_paterno)
            if trabajador.apellido_materno:
                apellidos.append(trabajador.apellido_materno)
            
            nombre_completo = trabajador.nombre
            if apellidos:
                nombre_completo += " " + " ".join(apellidos)

            item = AsistenciaDiariaItem(
                asistencia_id=asistencia.asistencia_id,
                id_empleado=trabajador.trabajador_id,
                numero_empleado=trabajador.numero_empleado,
                nombre=nombre_completo.strip(),
                categoria=trabajador.categoria.nombre if trabajador.categoria else "Sin categoría",
                horario=horario,
                entrada_real=entrada_real,
                salida_real=salida_real,
                estado=estado_item,
                tuvo_retardo=tuvo_retardo,
                salio_antes=salio_antes,
                actividad=asistencia.actividad
            )
            data_items.append(item)

        return AsistenciaDiariaResponse(
            fecha=fecha_consulta.strftime("%Y-%m-%d"),
            total=total,
            page=page,
            per_page=per_page,
            data=data_items
        )

    @staticmethod
    def get_reporte_asistencia_diaria(
        db: Session,
        fecha_consulta: Optional[date],
        categoria_id: Optional[int],
        page: int,
        per_page: int = 15
    ) -> DailyReportResponse:
        """
        Genera el reporte de asistencia de todos los trabajadores para una fecha y categoría dadas.
        Realiza un LEFT JOIN (outerjoin) para que aparezcan los trabajadores sin checada con estado 'falta'.
        """
        from app.schemas.reporte_schema import DailyReportResponse, DailyReportItem

        if not fecha_consulta:
            fecha_consulta = date.today()

        # Convertir categoria_id a string para pasarlo al repositorio
        categoria_str = str(categoria_id) if categoria_id else "todas"

        # Obtener los datos filtrados y paginados (LEFT JOIN con asistencia)
        resultados, total = AsistenciaRepository.get_trabajadores_con_asistencia(
            db,
            fecha_consulta=fecha_consulta,
            page=page,
            per_page=per_page,
            estado="todos",
            categoria=categoria_str,
            buscar=""
        )

        data_items = []
        for trabajador, asistencia in resultados:
            entrada_real = None
            salida_real = None
            if asistencia:
                if asistencia.entrada_real:
                    entrada_real = asistencia.entrada_real.strftime("%H:%M")
                if asistencia.salida_real:
                    salida_real = asistencia.salida_real.strftime("%H:%M")
                estado_item = asistencia.estado
                tuvo_retardo = asistencia.tuvo_retardo
                salio_antes = asistencia.salio_antes
            else:
                # Si no hay registro de asistencia ese día, el estado por defecto es 'falta'
                estado_item = "falta"
                tuvo_retardo = 0
                salio_antes = 0

            # Construir nombre completo
            apellidos = []
            if trabajador.apellido_paterno:
                apellidos.append(trabajador.apellido_paterno)
            if trabajador.apellido_materno:
                apellidos.append(trabajador.apellido_materno)
            
            nombre_completo = trabajador.nombre
            if apellidos:
                nombre_completo += " " + " ".join(apellidos)

            item = DailyReportItem(
                trabajador_id=trabajador.trabajador_id,
                numero_empleado=trabajador.numero_empleado,
                nombre=nombre_completo.strip(),
                categoria=trabajador.categoria.nombre if trabajador.categoria else "Sin categoría",
                entrada_real=entrada_real,
                salida_real=salida_real,
                estado=estado_item,
                tuvo_retardo=tuvo_retardo,
                salio_antes=salio_antes
            )
            data_items.append(item)

        return DailyReportResponse(
            total=total,
            page=page,
            data=data_items
        )

    @staticmethod
    def guardar_actividad(db: Session, asistencia_id: int, descripcion: str) -> ActividadResponse:
        """
        Registra o actualiza la actividad realizada en una asistencia (RF-42, RF-43).
        """
        asistencia = AsistenciaRepository.get_by_id(db, asistencia_id)
        if not asistencia:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Asistencia no encontrada"
            )

        asistencia = AsistenciaRepository.set_actividad(db, asistencia, descripcion.strip())
        return ActividadResponse(
            asistencia_id=asistencia.asistencia_id,
            actividad=asistencia.actividad
        )

    @staticmethod
    def eliminar_actividad(db: Session, asistencia_id: int) -> ActividadResponse:
        """
        Elimina la actividad registrada en una asistencia (RF-44).
        """
        asistencia = AsistenciaRepository.get_by_id(db, asistencia_id)
        if not asistencia:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Asistencia no encontrada"
            )

        asistencia = AsistenciaRepository.set_actividad(db, asistencia, None)
        return ActividadResponse(
            asistencia_id=asistencia.asistencia_id,
            actividad=asistencia.actividad
        )
