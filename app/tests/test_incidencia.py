# Pruebas unitarias y de integración para incidencia
import pytest
from fastapi.testclient import TestClient
from fastapi import status
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session

from app.main import app
from app.core.dependencies import get_current_user
from app.models.usuario_sistema_model import UsuarioSistema
from app.modules.incidencia.service import IncidenciaService
from app.modules.incidencia.repository import IncidenciaRepository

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

def test_delete_incidencia_success(mock_auth):
    """Test successful physical deletion of an incidence."""
    with patch.object(IncidenciaService, "delete_incidencia", return_value=True) as mock_delete:
        response = client.delete("/incidencias/INC-001")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"message": "ok"}
        mock_delete.assert_called_once()


def test_delete_incidencia_not_found(mock_auth):
    """Test deletion of a non-existing incidence returns 404."""
    with patch.object(IncidenciaService, "delete_incidencia", return_value=False) as mock_delete:
        response = client.delete("/incidencias/INC-999")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "no existe" in response.json()["detail"]
        mock_delete.assert_called_once()


def test_delete_incidencia_unauthorized():
    """Test deletion fails with 401 when not authenticated."""
    response = client.delete("/incidencias/INC-001")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# --- Test Servicio (Lógica de Negocio) ---

def test_service_delete_incidencia_success():
    """Test IncidenciaService.delete_incidencia calls repository methods correctly when incidence exists."""
    mock_db = MagicMock(spec=Session)
    mock_incidencia = MagicMock()
    
    with patch.object(IncidenciaRepository, "get_by_folio", return_value=mock_incidencia) as mock_get, \
         patch.object(IncidenciaRepository, "delete") as mock_repo_delete:
         
        result = IncidenciaService.delete_incidencia(mock_db, "INC-001")
        
        assert result is True
        mock_get.assert_called_once_with(mock_db, "INC-001")
        mock_repo_delete.assert_called_once_with(mock_db, mock_incidencia)


def test_service_delete_incidencia_not_found():
    """Test IncidenciaService.delete_incidencia returns False when incidence does not exist."""
    mock_db = MagicMock(spec=Session)
    
    with patch.object(IncidenciaRepository, "get_by_folio", return_value=None) as mock_get, \
         patch.object(IncidenciaRepository, "delete") as mock_repo_delete:
         
        result = IncidenciaService.delete_incidencia(mock_db, "INC-999")
        
        assert result is False
        mock_get.assert_called_once_with(mock_db, "INC-999")
        mock_repo_delete.assert_not_called()
