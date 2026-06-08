import pytest
from datetime import date, datetime
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.core.dependencies import get_current_user
from app.models.categoria_model import Categoria
from app.models.trabajador_model import Trabajador
from app.models.asistencia_model import Asistencia
from app.models.usuario_sistema_model import UsuarioSistema
from app.models.incidencia_model import Incidencia

# Configurar motor de base de datos SQLite en memoria para pruebas
SQLALCHEMY_DATABASE_URL = "sqlite://"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Dependencia de DB override para pruebas
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

# Dependencia de usuario override para pruebas
def override_get_current_user():
    return UsuarioSistema(
        usuario_sistema_id=1,
        nombre="Usuario Prueba",
        email="test@quintal.com",
        rol="admin",
        activo=1
    )

app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_current_user] = override_get_current_user

@pytest.fixture(scope="module", autouse=True)
def setup_database():
    # Crear tablas
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    # Insertar usuario del sistema de prueba
    usuario = UsuarioSistema(
        usuario_sistema_id=1,
        nombre="Usuario Prueba",
        email="test@quintal.com",
        password="hashed_password",
        rol="admin",
        activo=1
    )
    db.add(usuario)
    db.commit()

    # Insertar categoría de prueba
    categoria = Categoria(categoria_id=1, nombre="Albañil", descripcion="Trabajos de albañilería", activo=1)
    db.add(categoria)
    db.commit()

    # Insertar trabajador de prueba
    trabajador = Trabajador(
        trabajador_id=1,
        numero_empleado="EMP-001",
        nombre="Juan",
        apellido_paterno="Pérez",
        apellido_materno="López",
        activo=1,
        categoria_id=1
    )
    db.add(trabajador)
    db.commit()

    # Insertar segundo trabajador de prueba para dar de baja
    trabajador_baja = Trabajador(
        trabajador_id=2,
        numero_empleado="EMP-002",
        nombre="María",
        apellido_paterno="Sánchez",
        apellido_materno="Gómez",
        activo=1,
        categoria_id=1
    )
    db.add(trabajador_baja)
    db.commit()

    # Insertar asistencias de prueba
    asistencias = [
        Asistencia(
            asistencia_id=101,
            trabajador_id=1,
            fecha=date(2026, 5, 25),
            entrada_real=datetime(2026, 5, 25, 7, 5),
            salida_real=datetime(2026, 5, 25, 16, 0),
            estado="puntual",
            tuvo_retardo=0,
            salio_antes=0
        ),
        Asistencia(
            asistencia_id=102,
            trabajador_id=1,
            fecha=date(2026, 5, 26),
            entrada_real=datetime(2026, 5, 26, 7, 20),
            salida_real=datetime(2026, 5, 26, 16, 5),
            estado="puntual",
            tuvo_retardo=1,
            salio_antes=0
        ),
        Asistencia(
            asistencia_id=103,
            trabajador_id=1,
            fecha=date(2026, 5, 27),
            entrada_real=datetime(2026, 5, 27, 7, 2),
            salida_real=datetime(2026, 5, 27, 16, 5),
            estado="puntual",
            tuvo_retardo=0,
            salio_antes=0
        ),
        Asistencia(
            asistencia_id=104,
            trabajador_id=1,
            fecha=date(2026, 5, 28),
            entrada_real=None,
            salida_real=None,
            estado="falta",
            tuvo_retardo=0,
            salio_antes=0
        ),
        Asistencia(
            asistencia_id=105,
            trabajador_id=1,
            fecha=date(2026, 5, 24),
            entrada_real=None,
            salida_real=None,
            estado="falta",
            tuvo_retardo=0,
            salio_antes=0
        ),
    ]
    db.add_all(asistencias)
    db.commit()

    # Insertar incidencias de prueba
    incidencias = [
        Incidencia(
            folio="INC-EX1",
            tipo="permiso_sin_goce",
            observaciones="Asunto familiar — sin constancia presentada.",
            usuario_sistema_id=1,
            asistencia_id=105  # Asistencia de fecha 2026-05-24
        ),
        Incidencia(
            folio="INC-EX2",
            tipo="justificada",
            observaciones="Justificante médico presentado",
            usuario_sistema_id=1,
            asistencia_id=104  # Asistencia de fecha 2026-05-28
        ),
    ]
    db.add_all(incidencias)
    db.commit()

    db.close()
    yield
    # Limpiar tablas
    Base.metadata.drop_all(bind=engine)

def test_get_asistencia_historial_success():
    client = TestClient(app)
    # Solicitar historial del trabajador 1 (debe retornar 5 asistencias en total)
    response = client.get("/trabajadores/1/asistencia?page=1&per_page=2")
    assert response.status_code == 200
    res_data = response.json()
    
    assert "total" in res_data
    assert "data" in res_data
    assert res_data["total"] == 5
    assert len(res_data["data"]) == 2
    
    # Comprobar ordenamiento descendente (primero 2026-05-28, luego 2026-05-27)
    assert res_data["data"][0]["fecha"] == "2026-05-28"
    assert res_data["data"][0]["entrada_real"] is None
    assert res_data["data"][0]["estado"] == "falta"
    
    assert res_data["data"][1]["fecha"] == "2026-05-27"
    assert res_data["data"][1]["entrada_real"] == "07:02"
    assert res_data["data"][1]["salida_real"] == "16:05"
    assert res_data["data"][1]["estado"] == "puntual"
    assert res_data["data"][1]["tuvo_retardo"] == 0

def test_get_asistencia_historial_pagination():
    client = TestClient(app)
    # Solicitar segunda página
    response = client.get("/trabajadores/1/asistencia?page=2&per_page=2")
    assert response.status_code == 200
    res_data = response.json()
    
    assert res_data["total"] == 5
    assert len(res_data["data"]) == 2
    
    # Comprobar registros de página 2 (primero 2026-05-26, luego 2026-05-25)
    assert res_data["data"][0]["fecha"] == "2026-05-26"
    assert res_data["data"][0]["entrada_real"] == "07:20"
    assert res_data["data"][0]["tuvo_retardo"] == 1
    
    assert res_data["data"][1]["fecha"] == "2026-05-25"
    assert res_data["data"][1]["entrada_real"] == "07:05"

def test_get_asistencia_historial_not_found():
    client = TestClient(app)
    # ID de trabajador inexistente
    response = client.get("/trabajadores/999/asistencia")
    assert response.status_code == 404
    assert response.json()["detail"] == "Trabajador no encontrado"

# --- Pruebas para incidencias de trabajador ---

def test_get_incidencias_success():
    client = TestClient(app)
    # Solicitar incidencias del trabajador 1
    response = client.get("/trabajadores/1/incidencias?page=1&per_page=2")
    assert response.status_code == 200
    res_data = response.json()
    
    assert "total" in res_data
    assert "data" in res_data
    assert res_data["total"] == 2
    assert len(res_data["data"]) == 2
    
    # Comprobar ordenamiento descendente por la fecha de la asistencia (primero 2026-05-28, luego 2026-05-24)
    assert res_data["data"][0]["folio"] == "INC-EX2"
    assert res_data["data"][0]["tipo"] == "justificada"
    assert res_data["data"][0]["fecha"] == "2026-05-28"
    assert res_data["data"][0]["observaciones"] == "Justificante médico presentado"

    assert res_data["data"][1]["folio"] == "INC-EX1"
    assert res_data["data"][1]["tipo"] == "permiso_sin_goce"
    assert res_data["data"][1]["fecha"] == "2026-05-24"
    assert res_data["data"][1]["observaciones"] == "Asunto familiar — sin constancia presentada."

def test_get_incidencias_pagination():
    client = TestClient(app)
    # Solicitar incidencias con paginación
    response = client.get("/trabajadores/1/incidencias?page=2&per_page=1")
    assert response.status_code == 200
    res_data = response.json()
    
    assert res_data["total"] == 2
    assert len(res_data["data"]) == 1
    
    # Comprobar que en la página 2 con per_page=1 nos da la incidencia más antigua (2026-05-24)
    assert res_data["data"][0]["folio"] == "INC-EX1"
    assert res_data["data"][0]["fecha"] == "2026-05-24"

def test_get_incidencias_not_found():
    client = TestClient(app)
    # ID de trabajador inexistente
    response = client.get("/trabajadores/999/incidencias")
    assert response.status_code == 404
    assert response.json()["detail"] == "Trabajador no encontrado"

# --- Pruebas para dar de baja trabajador ---

def test_dar_de_baja_success():
    client = TestClient(app)
    # Dar de baja al trabajador 2
    response = client.delete("/trabajadores/2")
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["numero_empleado"] == "EMP-002"
    assert res_data["nombre_completo"] == "María Sánchez Gómez"

    # Verificar que al intentar consultarlo de nuevo, ya no existe (baja lógica)
    response_get = client.get("/trabajadores/2/asistencia")
    assert response_get.status_code == 404

    # Intentar darlo de baja de nuevo debería retornar 404 (ya que get_by_id no lo encuentra)
    response_delete_again = client.delete("/trabajadores/2")
    assert response_delete_again.status_code == 404

def test_dar_de_baja_not_found():
    client = TestClient(app)
    # Intentar dar de baja a un trabajador inexistente
    response = client.delete("/trabajadores/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Trabajador no encontrado"
