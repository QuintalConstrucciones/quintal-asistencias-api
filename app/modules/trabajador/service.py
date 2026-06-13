# Lógica de negocio / servicio para trabajador
from datetime import date
from sqlalchemy.orm import Session
from typing import Optional
from starlette import status
from starlette.exceptions import HTTPException

from app.models.categoria_model import Categoria
from app.models.turno_model import Turno
from app.modules.trabajador.repository import TrabajadorRepository
from app.schemas.trabajador_schema import (
    TrabajadorListItem, TrabajadorListResponse,
    TrabajadorDetalleResponse, TrabajadorDetalleTurnoDefault, TrabajadorDetalleExcepcion,
    TrabajadorCreateInput, TrabajadorCreateResponse,
    TrabajadorUpdateInput, TrabajadorUpdateResponse,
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
    def crear_trabajador(
        db: Session,
        payload: TrabajadorCreateInput,
    ) -> TrabajadorCreateResponse:
        """
        Crea un trabajador y genera automáticamente sus registros en turno_dia_semana:
          - 1 registro es_default=1, dia_semana=NULL  → turno general.
          - 1 registro es_default=0 por cada excepción enviada.
        La fecha_inicio de cada registro se toma de fecha_ingreso (o la fecha actual si no se proporcionó).
        Todo ocurre en una sola transacción.
        """
        # 1. Unicidad: número de empleado
        if TrabajadorRepository.get_by_numero_empleado(db, payload.numero_empleado):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe un trabajador con el número de empleado '{payload.numero_empleado}'",
            )

        # 2. Unicidad: CURP
        if payload.curp and TrabajadorRepository.get_by_curp(db, payload.curp):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe un trabajador con la CURP '{payload.curp}'",
            )

        # 3. Unicidad: NSS
        if payload.nss and TrabajadorRepository.get_by_nss(db, payload.nss):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe un trabajador con el NSS '{payload.nss}'",
            )

        # 4. Validar que la categoría exista
        categoria = db.query(Categoria).filter(
            Categoria.categoria_id == payload.categoria_id,
            Categoria.deleted_at.is_(None)
        ).first()
        if not categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No se encontró la categoría con ID {payload.categoria_id}",
            )

        # 5. Validar que el turno default exista
        turno_default = db.query(Turno).filter(
            Turno.turno_id == payload.turno_default_id,
            Turno.deleted_at.is_(None)
        ).first()
        if not turno_default:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No se encontró el turno con ID {payload.turno_default_id}",
            )

        # 6. Validar que los turnos de cada excepción existan
        for exc in (payload.excepciones or []):
            turno_exc = db.query(Turno).filter(
                Turno.turno_id == exc.turno_id,
                Turno.deleted_at.is_(None)
            ).first()
            if not turno_exc:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"No se encontró el turno de excepción con ID {exc.turno_id}",
                )

        # 7. Fecha de inicio para los registros turno_dia_semana
        fecha_inicio: date = payload.fecha_ingreso or date.today()

        # 8. Crear el trabajador (flush para obtener el ID antes del commit)
        trabajador = TrabajadorRepository.create(
            db=db,
            numero_empleado=payload.numero_empleado,
            nombre=payload.nombre,
            apellido_paterno=payload.apellido_paterno,
            apellido_materno=payload.apellido_materno,
            curp=payload.curp,
            nss=payload.nss,
            fecha_nacimiento=payload.fecha_nacimiento,
            fecha_ingreso=payload.fecha_ingreso,
            categoria_id=payload.categoria_id,
        )

        # 9. Turno general (es_default=1, dia_semana=NULL)
        TrabajadorRepository.create_turno_dia_semana(
            db=db,
            trabajador_id=trabajador.trabajador_id,
            turno_id=payload.turno_default_id,
            es_default=1,
            dia_semana=None,
            fecha_inicio=fecha_inicio,
        )

        # 10. Excepciones por día de la semana (es_default=0)
        for exc in (payload.excepciones or []):
            TrabajadorRepository.create_turno_dia_semana(
                db=db,
                trabajador_id=trabajador.trabajador_id,
                turno_id=exc.turno_id,
                es_default=0,
                dia_semana=exc.dia_semana,
                fecha_inicio=fecha_inicio,
            )

        # 11. Confirmar toda la transacción en un único commit
        db.commit()
        db.refresh(trabajador)

        # 12. Reprocesar checadas raw pendientes para este número de empleado.
        #     El trabajador ya quedó persistido (paso 11); si el reproceso falla
        #     no debe tumbar la creación. Se revierte la sesión y se continúa
        #     (las checadas pendientes podrán reprocesarse reimportando).
        if payload.numero_empleado:
            from app.modules.importacion_checador.service import ImportacionService
            try:
                ImportacionService.reprocesar_no_encontrados(
                    db, trabajador.trabajador_id, payload.numero_empleado
                )
            except Exception:
                db.rollback()

        # 13. Nombre completo para la respuesta
        partes = [trabajador.nombre, trabajador.apellido_paterno]
        if trabajador.apellido_materno:
            partes.append(trabajador.apellido_materno)
        nombre_completo = " ".join(partes)

        return TrabajadorCreateResponse(
            numero_empleado=trabajador.numero_empleado,
            nombre_completo=nombre_completo,
        )

    @staticmethod
    def actualizar_trabajador(
        db: Session,
        trabajador_id: int,
        payload: TrabajadorUpdateInput,
    ) -> TrabajadorUpdateResponse:
        """
        Actualiza un trabajador (RF-25). Reemplaza por completo su configuración de
        turnos: marca como eliminados los turno_dia_semana actuales y crea de nuevo
        el turno general y las excepciones enviadas. No afecta el historial previo de
        asistencias e incidencias. Todo ocurre en una sola transacción.
        """
        # 1. Existencia
        trabajador = TrabajadorRepository.get_by_id(db, trabajador_id)
        if not trabajador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trabajador no encontrado"
            )

        # 2. Unicidad (excluyendo al propio trabajador)
        existente_num = TrabajadorRepository.get_by_numero_empleado(db, payload.numero_empleado)
        if existente_num and existente_num.trabajador_id != trabajador_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe un trabajador con el número de empleado '{payload.numero_empleado}'",
            )

        if payload.curp:
            existente_curp = TrabajadorRepository.get_by_curp(db, payload.curp)
            if existente_curp and existente_curp.trabajador_id != trabajador_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Ya existe un trabajador con la CURP '{payload.curp}'",
                )

        if payload.nss:
            existente_nss = TrabajadorRepository.get_by_nss(db, payload.nss)
            if existente_nss and existente_nss.trabajador_id != trabajador_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Ya existe un trabajador con el NSS '{payload.nss}'",
                )

        # 3. Validar categoría
        categoria = db.query(Categoria).filter(
            Categoria.categoria_id == payload.categoria_id,
            Categoria.deleted_at.is_(None)
        ).first()
        if not categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No se encontró la categoría con ID {payload.categoria_id}",
            )

        # 4. Validar turno default
        turno_default = db.query(Turno).filter(
            Turno.turno_id == payload.turno_default_id,
            Turno.deleted_at.is_(None)
        ).first()
        if not turno_default:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No se encontró el turno con ID {payload.turno_default_id}",
            )

        # 5. Validar turnos de excepciones
        for exc in (payload.excepciones or []):
            turno_exc = db.query(Turno).filter(
                Turno.turno_id == exc.turno_id,
                Turno.deleted_at.is_(None)
            ).first()
            if not turno_exc:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"No se encontró el turno de excepción con ID {exc.turno_id}",
                )

        # 6. Actualizar datos generales
        TrabajadorRepository.update(
            db=db,
            trabajador=trabajador,
            numero_empleado=payload.numero_empleado,
            nombre=payload.nombre,
            apellido_paterno=payload.apellido_paterno,
            apellido_materno=payload.apellido_materno,
            curp=payload.curp,
            nss=payload.nss,
            fecha_nacimiento=payload.fecha_nacimiento,
            fecha_ingreso=payload.fecha_ingreso,
            categoria_id=payload.categoria_id,
        )

        # 7. Reemplazar configuración de turnos
        fecha_inicio: date = payload.fecha_ingreso or date.today()
        TrabajadorRepository.soft_delete_turnos_dia_semana(db, trabajador_id)

        TrabajadorRepository.create_turno_dia_semana(
            db=db,
            trabajador_id=trabajador_id,
            turno_id=payload.turno_default_id,
            es_default=1,
            dia_semana=None,
            fecha_inicio=fecha_inicio,
        )
        for exc in (payload.excepciones or []):
            TrabajadorRepository.create_turno_dia_semana(
                db=db,
                trabajador_id=trabajador_id,
                turno_id=exc.turno_id,
                es_default=0,
                dia_semana=exc.dia_semana,
                fecha_inicio=fecha_inicio,
            )

        db.commit()
        db.refresh(trabajador)

        partes = [trabajador.nombre, trabajador.apellido_paterno]
        if trabajador.apellido_materno:
            partes.append(trabajador.apellido_materno)
        nombre_completo = " ".join(partes)

        return TrabajadorUpdateResponse(
            numero_empleado=trabajador.numero_empleado,
            nombre_completo=nombre_completo,
        )


    @staticmethod
    def get_detalle(db: Session, trabajador_id: int) -> TrabajadorDetalleResponse:
        trabajador, turno_default, excepciones_tds = TrabajadorRepository.get_detalle(db, trabajador_id)

        if not trabajador:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trabajador no encontrado")

        turno_default_dto = None
        if turno_default and turno_default.hora_entrada and turno_default.hora_salida:
            turno_default_dto = TrabajadorDetalleTurnoDefault(
                turno_id=turno_default.turno_id,
                nombre=turno_default.nombre,
                hora_entrada=turno_default.hora_entrada.strftime("%H:%M"),
                hora_salida=turno_default.hora_salida.strftime("%H:%M")
            )

        excepciones_dto = []
        for tds in excepciones_tds:
            turno = tds.turno
            excepciones_dto.append(TrabajadorDetalleExcepcion(
                dia_semana=tds.dia_semana,
                turno_id=tds.turno_id,
                turno_nombre=turno.nombre if turno else "Desconocido",
                hora_entrada=turno.hora_entrada.strftime("%H:%M") if turno and turno.hora_entrada else None,
                hora_salida=turno.hora_salida.strftime("%H:%M") if turno and turno.hora_salida else None
            ))

        return TrabajadorDetalleResponse(
            trabajador_id=trabajador.trabajador_id,
            numero_empleado=trabajador.numero_empleado,
            nombre=trabajador.nombre,
            apellido_paterno=trabajador.apellido_paterno,
            apellido_materno=trabajador.apellido_materno,
            curp=trabajador.curp,
            nss=trabajador.nss,
            fecha_nacimiento=trabajador.fecha_nacimiento.strftime("%Y-%m-%d") if trabajador.fecha_nacimiento else None,
            fecha_ingreso=trabajador.fecha_ingreso.strftime("%Y-%m-%d") if trabajador.fecha_ingreso else None,
            categoria_id=trabajador.categoria_id,
            categoria=trabajador.categoria.nombre if trabajador.categoria else "",
            activo=trabajador.activo,
            turno_default=turno_default_dto,
            excepciones=excepciones_dto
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
        Valida que el trabajador exista. Incluye trabajadores dados de baja.
        """
        # 1. Validar que el trabajador exista (incluyendo inactivos)
        trabajador = TrabajadorRepository.get_by_id_incluyendo_inactivos(db, trabajador_id)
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
        Valida que el trabajador exista. Incluye trabajadores dados de baja.
        """
        # 1. Validar que el trabajador exista (incluyendo inactivos)
        trabajador = TrabajadorRepository.get_by_id_incluyendo_inactivos(db, trabajador_id)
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
        # 1. Validar que el trabajador exista (incluyendo inactivos, para dar un
        #    mensaje correcto si ya está dado de baja).
        trabajador = TrabajadorRepository.get_by_id_incluyendo_inactivos(db, trabajador_id)
        if not trabajador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trabajador no encontrado"
            )

        # 2. No se puede dar de baja a un trabajador que ya está inactivo.
        if trabajador.activo == 0 or trabajador.deleted_at is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El trabajador ya está dado de baja"
            )

        # 3. Ejecutar soft delete en repositorio
        trabajador_desactivado = TrabajadorRepository.soft_delete(db, trabajador)

        # 4. Construir nombre completo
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
