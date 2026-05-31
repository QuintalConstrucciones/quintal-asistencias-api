from fastapi.testclient import TestClient
from unittest.mock import MagicMock
from app.main import app
from app.core.dependencies import get_current_user
from app.modules.importacion_checador.service import ImportacionChecadorService
from app.schemas.importacion_checador_schema import ImportacionChecadorResponse
from datetime import datetime

client = TestClient(app)

def test_upload_file_success(monkeypatch):
    # Mock get_current_user dependency
    mock_user = MagicMock()
    mock_user.usuario_sistema_id = 1
    app.dependency_overrides[get_current_user] = lambda: mock_user

    # Mock service layer
    mock_response = ImportacionChecadorResponse(
        importacion_checador_id=10,
        fecha_importacion=datetime.utcnow(),
        nombre_archivo="asistencia.txt",
        importado_por=1,
        registros_procesados=0,
        duplicados_descartados=0,
        no_registrados=0,
        tiempo_proceso=0.0,
        created_at=datetime.utcnow(),
        deleted_at=None
    )
    
    mock_upload = MagicMock(return_value=mock_response)
    monkeypatch.setattr(ImportacionChecadorService, "upload_file", mock_upload)

    # Test file upload
    file_content = b"00001,2026-05-30 08:00:00,1\n"
    response = client.post(
        "/importacion/upload",
        files={"file": ("asistencia.txt", file_content, "text/plain")}
    )

    # Assertions
    assert response.status_code == 201
    data = response.json()
    assert data["nombre_archivo"] == "asistencia.txt"
    assert data["importacion_checador_id"] == 10
    assert "contenido_archivo" not in data
    
    # Clean overrides
    app.dependency_overrides.clear()

def test_upload_file_invalid_extension():
    # Mock get_current_user dependency
    mock_user = MagicMock()
    app.dependency_overrides[get_current_user] = lambda: mock_user

    response = client.post(
        "/importacion/upload",
        files={"file": ("asistencia.csv", b"some,csv,data", "text/csv")}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Solo se permiten archivos con extensión .txt"
    
    app.dependency_overrides.clear()
