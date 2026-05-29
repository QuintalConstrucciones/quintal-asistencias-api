from fastapi import FastAPI
from app.routes import auth_routes, incidencia_routes

app = FastAPI(
    title="Quintal Control API",
    description="API Rest para el sistema de control de asistencias y tiempos de Quintal Construcciones",
    version="1.0.0"
)

# Registro de rutas
app.include_router(auth_routes.router)
app.include_router(incidencia_routes.router)

@app.get("/")
def read_root():
    return {"message": 
            """
            <h1>Bienvenido a la API de Quintal Control</h1>
            <p> Ingresa a <a href="/docs">/docs</a> para ver la documentación de la API y probar los endpoints.</p>
            """
            }