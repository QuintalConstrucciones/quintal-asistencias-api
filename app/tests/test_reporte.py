# Pruebas unitarias y de integración para reporte diario de asistencia
import pytest
from fastapi.testclient import TestClient
from fastapi import status
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session
from datetime import date

from app.main import app
from app.core.dependencies import get_current_user
from app.models.usuario_sistema_model import UsuarioSistema
from app.modules.asistencia.service import AsistenciaService
from app.modules.asistencia.repository import AsistenciaRepository
from app.schemas.reporte_schema import DailyReportResponse

client = TestClient(app)

# Mock user for dependency injection
mock_user = UsuarioSistema(
    usuario_sistema_id=1,
    nombre="Elias Admin",
    email="elias@quintal.com",
    rol="admin",
    activo=1
)

@pytest.fixture
def mock_auth():
    app.dependency_overrides[get_current_user] = lambda: mock_user
    yield
    app.dependency_overrides.clear()


# --- Test Rutas (FastAPI) ---

def test_get_reporte_asistencia_diaria_success(mock_auth):
    """Test successful retrieval of daily attendance report."""
    expected_response = {
        "total": 1,
        "page": 1,
        "data": [
            {
                "trabajador_id": 1,
                "numero_empleado": "1000",
                "nombre": "Andrés Medina Torres",
                "categoria": "Oficial",
                "entrada_real": "06:50",
                "salida_real": "17:00",
                "estado": "puntual",
                "tuvo_retardo": 0,
                "salio_antes": 0
            }
        ]
    }
    
    mock_service_response = DailyReportResponse(**expected_response)
    
    with patch.object(AsistenciaService, "get_reporte_asistencia_diaria", return_value=mock_service_response) as mock_get_reporte:
        response = client.get("/reportes/asistencia-diaria?fecha=2026-06-08&categoria_id=2&page=1")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == expected_response
        mock_get_reporte.assert_called_once()
        # Verificar argumentos pasados al servicio
        call_args = mock_get_reporte.call_args[1]
        assert call_args["fecha_consulta"] == date(2026, 6, 8)
        assert call_args["categoria_id"] == 2
        assert call_args["page"] == 1


def test_get_reporte_asistencia_diaria_unauthorized():
    """Test report endpoint fails with 401 when not authenticated."""
    response = client.get("/reportes/asistencia-diaria")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# --- Test Servicio (Lógica de Negocio) ---

def test_service_get_reporte_asistencia_diaria():
    """Test AsistenciaService.get_reporte_asistencia_diaria constructs response correctly."""
    mock_db = MagicMock(spec=Session)
    
    # Mock models and relationships
    mock_categoria = MagicMock()
    mock_categoria.nombre = "Oficial"
    
    mock_trabajador = MagicMock()
    mock_trabajador.trabajador_id = 1
    mock_trabajador.numero_empleado = "1000"
    mock_trabajador.nombre = "Andrés"
    mock_trabajador.apellido_paterno = "Medina"
    mock_trabajador.apellido_materno = "Torres"
    mock_trabajador.categoria = mock_categoria
    
    mock_asistencia = MagicMock()
    mock_entrada = MagicMock()
    mock_entrada.strftime.return_value = "06:50"
    mock_salida = MagicMock()
    mock_salida.strftime.return_value = "17:00"
    
    mock_asistencia.entrada_real = mock_entrada
    mock_asistencia.salida_real = mock_salida
    mock_asistencia.estado = "puntual"
    mock_asistencia.tuvo_retardo = 0
    mock_asistencia.salio_antes = 0

    
    repo_results = [(mock_trabajador, mock_asistencia)]
    
    with patch.object(AsistenciaRepository, "get_trabajadores_con_asistencia", return_value=(repo_results, 1)) as mock_repo_get:
        result = AsistenciaService.get_reporte_asistencia_diaria(
            db=mock_db,
            fecha_consulta=date(2026, 6, 8),
            categoria_id=2,
            page=1,
            per_page=15
        )
        
        mock_repo_get.assert_called_once_with(
            mock_db,
            fecha_consulta=date(2026, 6, 8),
            page=1,
            per_page=15,
            estado="todos",
            categoria="2",
            buscar=""
        )
        
        assert result.total == 1
        assert result.page == 1
        assert len(result.data) == 1
        item = result.data[0]
        assert item.trabajador_id == 1
        assert item.numero_empleado == "1000"
        assert item.nombre == "Andrés Medina Torres"
        assert item.categoria == "Oficial"
        assert item.entrada_real == "06:50"
        assert item.salida_real == "17:00"
        assert item.estado == "puntual"
        assert item.tuvo_retardo == 0
        assert item.salio_antes == 0


def test_service_get_reporte_asistencia_diaria_falta():
    """Test that workers without clock-in return with state 'falta'."""
    mock_db = MagicMock(spec=Session)
    
    mock_categoria = MagicMock()
    mock_categoria.nombre = "Oficial"
    
    mock_trabajador = MagicMock()
    mock_trabajador.trabajador_id = 2
    mock_trabajador.numero_empleado = "1001"
    mock_trabajador.nombre = "Juan"
    mock_trabajador.apellido_paterno = "Perez"
    mock_trabajador.apellido_materno = None
    mock_trabajador.categoria = mock_categoria
    
    # No attendance record (LEFT JOIN returns None for Asistencia)
    repo_results = [(mock_trabajador, None)]
    
    with patch.object(AsistenciaRepository, "get_trabajadores_con_asistencia", return_value=(repo_results, 1)):
        result = AsistenciaService.get_reporte_asistencia_diaria(
            db=mock_db,
            fecha_consulta=date(2026, 6, 8),
            categoria_id=None,
            page=1,
            per_page=15
        )
        
        assert result.total == 1
        assert len(result.data) == 1
        item = result.data[0]
        assert item.trabajador_id == 2
        assert item.numero_empleado == "1001"
        assert item.nombre == "Juan Perez"
        assert item.estado == "falta"
        assert item.entrada_real is None
        assert item.salida_real is None
        assert item.tuvo_retardo == 0
        assert item.salio_antes == 0
