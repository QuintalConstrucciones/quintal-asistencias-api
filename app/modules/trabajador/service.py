# Lógica de negocio / servicio para trabajador
from sqlalchemy.orm import Session
from starlette import status
from starlette.exceptions import HTTPException
from app.modules.trabajador.repository import TrabajadorRepository
from app.schemas.trabajador_schema import TrabajadorAsistenciaHistorialResponse, TrabajadorAsistenciaItem, TrabajadorIncidenciasResponse, TrabajadorIncidenciaItem

class TrabajadorService:
    @staticmethod
    def get_asistencia_historial(
        db: Session,
        trabajador_id: int,
        page: int,
        per_page: int
    ) -> TrabajadorAsistenciaHistorialResponse:
        """
        Obtiene y formatea el historial de asistencias de un trabajador.
        Valida que el trabajador exista.
        """
        # 1. Validar que el trabajador exista
        trabajador = TrabajadorRepository.get_by_id(db, trabajador_id)
        if not trabajador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trabajador no encontrado"
            )

        # 2. Consultar registros paginados e total
        resultados, total = TrabajadorRepository.get_asistencia_historial_paginated(
            db,
            trabajador_id=trabajador_id,
            page=page,
            per_page=per_page
        )

        # 3. Formatear los datos
        data_items = []
        for asistencia in resultados:
            entrada_real = None
            salida_real = None
            if asistencia.entrada_real:
                entrada_real = asistencia.entrada_real.strftime("%H:%M")
            if asistencia.salida_real:
                salida_real = asistencia.salida_real.strftime("%H:%M")

            item = TrabajadorAsistenciaItem(
                fecha=asistencia.fecha.strftime("%Y-%m-%d"),
                entrada_real=entrada_real,
                salida_real=salida_real,
                estado=asistencia.estado,
                tuvo_retardo=asistencia.tuvo_retardo,
                salio_antes=asistencia.salio_antes
            )
            data_items.append(item)

        return TrabajadorAsistenciaHistorialResponse(
            total=total,
            data=data_items
        )

    @staticmethod
    def get_incidencias(
        db: Session,
        trabajador_id: int,
        page: int,
        per_page: int
    ) -> TrabajadorIncidenciasResponse:
        """
        Obtiene y formatea el historial de incidencias de un trabajador.
        Valida que el trabajador exista.
        """
        # 1. Validar que el trabajador exista
        trabajador = TrabajadorRepository.get_by_id(db, trabajador_id)
        if not trabajador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trabajador no encontrado"
            )

        # 2. Consultar registros paginados e total
        resultados, total = TrabajadorRepository.get_incidencias_paginated(
            db,
            trabajador_id=trabajador_id,
            page=page,
            per_page=per_page
        )

        # 3. Formatear los datos
        data_items = []
        for incidencia in resultados:
            fecha_str = incidencia.asistencia.fecha.strftime("%Y-%m-%d") if incidencia.asistencia else ""

            item = TrabajadorIncidenciaItem(
                folio=incidencia.folio,
                tipo=incidencia.tipo,
                fecha=fecha_str,
                observaciones=incidencia.observaciones
            )
            data_items.append(item)

        return TrabajadorIncidenciasResponse(
            total=total,
            data=data_items
        )
