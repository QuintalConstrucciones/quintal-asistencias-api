# Lógica de negocio / servicio para trabajador
from sqlalchemy.orm import Session
from typing import Optional
from starlette import status
from starlette.exceptions import HTTPException
from app.modules.trabajador.repository import TrabajadorRepository
from app.schemas.trabajador_schema import (
    TrabajadorListItem, TrabajadorListResponse,
    TrabajadorAsistenciaHistorialResponse, TrabajadorAsistenciaItem,
    TrabajadorIncidenciasResponse, TrabajadorIncidenciaItem,
    TrabajadorBajaResponse
)

class TrabajadorService:
    @staticmethod
    def listar_trabajadores(
        db: Session,
        buscar: Optional[str],
        categoria_id: Optional[int],
        turno_id: Optional[int],
        activo: Optional[int],
        page: int,
        per_page: int
    ) -> TrabajadorListResponse:
        """
        Lista trabajadores con filtros opcionales de búsqueda, categoría, turno y estado.
        Por defecto solo retorna trabajadores activos.
        """
        resultados, total = TrabajadorRepository.get_trabajadores_paginated(
            db=db,
            buscar=buscar,
            categoria_id=categoria_id,
            turno_id=turno_id,
            activo=activo,
            page=page,
            per_page=per_page
        )

        data_items = []
        for trabajador, categoria, turno in resultados:
            # Nombre completo
            partes = [trabajador.nombre]
            if trabajador.apellido_paterno:
                partes.append(trabajador.apellido_paterno)
            if trabajador.apellido_materno:
                partes.append(trabajador.apellido_materno)
            nombre_completo = " ".join(partes)

            # Horario del turno
            turno_horario = None
            turno_nombre = None
            if turno:
                turno_nombre = turno.nombre
                if turno.hora_entrada and turno.hora_salida:
                    turno_horario = (
                        f"{turno.hora_entrada.strftime('%H:%M')} - "
                        f"{turno.hora_salida.strftime('%H:%M')}"
                    )

            data_items.append(TrabajadorListItem(
                trabajador_id=trabajador.trabajador_id,
                numero_empleado=trabajador.numero_empleado,
                nombre=nombre_completo,
                curp=trabajador.curp,
                nss=trabajador.nss,
                categoria=categoria.nombre,
                turno_nombre=turno_nombre,
                turno_horario=turno_horario,
                activo=trabajador.activo
            ))

        return TrabajadorListResponse(
            total=total,
            page=page,
            per_page=per_page,
            data=data_items
        )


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

    @staticmethod
    def dar_de_baja(db: Session, trabajador_id: int) -> TrabajadorBajaResponse:
        """
        Realiza la baja lógica (soft delete) de un trabajador.
        Valida que el trabajador exista y esté activo.
        """
        # 1. Validar que el trabajador exista
        trabajador = TrabajadorRepository.get_by_id(db, trabajador_id)
        if not trabajador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trabajador no encontrado"
            )

        # 2. Ejecutar soft delete en repositorio
        trabajador_desactivado = TrabajadorRepository.soft_delete(db, trabajador)

        # 3. Construir nombre completo
        apellidos = []
        if trabajador_desactivado.apellido_paterno:
            apellidos.append(trabajador_desactivado.apellido_paterno)
        if trabajador_desactivado.apellido_materno:
            apellidos.append(trabajador_desactivado.apellido_materno)
        
        nombre_completo = trabajador_desactivado.nombre
        if apellidos:
            nombre_completo += " " + " ".join(apellidos)

        return TrabajadorBajaResponse(
            numero_empleado=trabajador_desactivado.numero_empleado,
            nombre_completo=nombre_completo.strip()
        )
