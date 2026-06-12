from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import (
    auth_routes, 
    asistencia_routes, 
    categoria_routes, 
    incidencia_routes, 
    trabajador_routes, 
    turno_routes, 
    importacion_checador_routes, 
    reporte_routes
)



app = FastAPI(
    title="Quintal Control API",
    description="API Rest para el sistema de control de asistencias y tiempos de Quintal Construcciones",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registro de rutas
app.include_router(auth_routes.router)
app.include_router(asistencia_routes.router)
app.include_router(categoria_routes.router)
app.include_router(incidencia_routes.router)
app.include_router(trabajador_routes.router)
app.include_router(turno_routes.router)
app.include_router(auth_routes.router)
app.include_router(asistencia_routes.router)
app.include_router(categoria_routes.router)
app.include_router(incidencia_routes.router)
app.include_router(trabajador_routes.router)  # Viene de develop
app.include_router(importacion_checador_routes.router)
app.include_router(turno_routes.router)
app.include_router(reporte_routes.router)     # Viene de feature/reporte_diario


@app.get("/")
def read_root():
    return {"message": 
            """
            <h1>Bienvenido a la API de Quintal Control</h1>
            <p> Ingresa a <a href="/docs">/docs</a> para ver la documentación de la API y probar los endpoints.</p>
            """
            }