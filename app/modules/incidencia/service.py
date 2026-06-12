# Lógica de negocio / servicio para incidencia
import re
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.incidencia_model import Incidencia
from app.schemas.incidencia_schema import IncidenciaCreate, IncidenciaUpdate
from app.modules.incidencia.repository import IncidenciaRepository

class IncidenciaService:
    @staticmethod
    def generate_next_folio(db: Session) -> str:
        """
        Genera el siguiente folio secuencial único para una incidencia.
        El formato de salida es 'INC-XXX' (por ejemplo: INC-001, INC-008, INC-010).
        """
        last_folio = IncidenciaRepository.get_last_folio(db)
        if not last_folio:
            return "INC-001"
        
        # Intentar extraer la parte numérica usando regex
        match = re.match(r"^INC-(\d+)$", last_folio)
        if match:
            current_num = int(match.group(1))
            next_num = current_num + 1
            return f"INC-{next_num:03d}"
        
        return "INC-001"

    @staticmethod
    def create_incidencia(db: Session, data: IncidenciaCreate, current_user_id: int) -> Incidencia:
        """
        Registra una nueva incidencia en la base de datos.
        
        - Genera automáticamente un folio secuencial único.
        - Asigna el ID del usuario autenticado (extraído de JWT) al campo usuario_sistema_id (autorizado_por).
        """
        # 1. Generar folio secuencial
        folio = IncidenciaService.generate_next_folio(db)
        
        # 2. Instanciar el modelo mapeando los campos correspondientes.
        # Sobreescribimos usuario_sistema_id (autorizado_por) con el ID del token JWT del usuario actual.
        nueva_incidencia = Incidencia(
            folio=folio,
            tipo=data.tipo,
            observaciones=data.observaciones,
            usuario_sistema_id=current_user_id,
            asistencia_id=data.asistencia_id
        )
        
        # 3. Insertar el registro en la base de datos usando el repositorio
        try:
            return IncidenciaRepository.create(db, nueva_incidencia)
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error interno al guardar la incidencia en la base de datos: {str(e)}"
            )

    @staticmethod
    def update_incidencia(db: Session, folio: str, data: IncidenciaUpdate, current_user_id: int) -> Incidencia | None:
        """
        Actualiza de forma parcial una incidencia existente por su folio.
        
        - Si no se encuentra, retorna None.
        - Aplica cambios dinámicamente ignorando valores nulos no enviados (exclude_unset=True).
        - Registra al usuario autenticado actual como el autorizador de la modificación.
        """
        # 1. Buscar la incidencia existente en la base de datos
        incidencia = IncidenciaRepository.get_by_folio(db, folio)
        if not incidencia:
            return None
        
        # 2. Regla de Negocio Pendiente (TODO)
        # TODO: Validar que la incidencia solo sea editable si corresponde a un periodo abierto
        
        # 3. Convertir el esquema a diccionario ignorando los valores no provistos en la petición
        update_data = data.model_dump(exclude_unset=True)
        
        # 4. Omitir trabajador_id si fue enviado, ya que la relación es por asistencia_id en el modelo Incidencia
        update_data.pop("trabajador_id", None)
        
        # 5. Aplicar dinámicamente los campos actualizados al modelo
        for key, value in update_data.items():
            setattr(incidencia, key, value)
            
        # 6. Actualizar el usuario que autoriza / modifica la incidencia
        incidencia.usuario_sistema_id = current_user_id
            
        try:
            db.commit()
            db.refresh(incidencia)
            return incidencia
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error interno al actualizar la incidencia en la base de datos: {str(e)}"
            )

    @staticmethod
    def delete_incidencia(db: Session, folio: str) -> Incidencia | None:
        """
        Realiza la baja lógica (soft delete) de una incidencia por su folio (RF-49).
        Retorna None si no existe o ya fue eliminada.
        """
        incidencia = IncidenciaRepository.get_by_folio(db, folio)
        if not incidencia or incidencia.deleted_at is not None:
            return None
        return IncidenciaRepository.soft_delete(db, incidencia)

    @staticmethod
    def list_incidencias(
        db: Session,
        buscar: str = None,
        tipo: str = None,
        page: int = 1,
        per_page: int = 5
    ):
        """
        Obtiene la lista paginada y filtrada de incidencias con la información formateada.
        """
        from app.schemas.incidencia_schema import IncidenciaListResponse, IncidenciaListItem
        from typing import Optional

        data, total = IncidenciaRepository.list_incidencias(
            db=db,
            buscar=buscar,
            tipo=tipo,
            page=page,
            per_page=per_page
        )

        items = []
        for inc in data:
            trabajador = inc.asistencia.trabajador
            apellidos = []
            if trabajador.apellido_paterno:
                apellidos.append(trabajador.apellido_paterno)
            if trabajador.apellido_materno:
                apellidos.append(trabajador.apellido_materno)

            nombre_completo = trabajador.nombre
            if apellidos:
                nombre_completo += " " + " ".join(apellidos)

            items.append(IncidenciaListItem(
                folio=inc.folio,
                numero_empleado=trabajador.numero_empleado,
                trabajador=nombre_completo.strip(),
                tipo=inc.tipo,
                fecha=inc.asistencia.fecha.strftime("%Y-%m-%d"),
                observaciones=inc.observaciones,
                registrada_por=inc.usuario.nombre if inc.usuario else "Desconocido",
                created_at=inc.created_at.strftime("%Y-%m-%d %H:%M:%S")
            ))

        return IncidenciaListResponse(
            total=total,
            page=page,
            per_page=per_page,
            data=items
        )

    @staticmethod
    def delete_incidencia(db: Session, folio: str) -> bool:
        """
        Elimina físicamente una incidencia por su folio.
        """
        incidencia = IncidenciaRepository.get_by_folio(db, folio)
        if not incidencia:
            return False
        
        try:
            IncidenciaRepository.delete(db, incidencia)
            return True
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error interno al eliminar la incidencia de la base de datos: {str(e)}"
            )


