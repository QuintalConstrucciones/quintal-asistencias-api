import uvicorn
from app.core.config import settings

if __name__ == "__main__":
    # Inicia el servidor de desarrollo FastAPI usando uvicorn
    # y los valores definidos en la configuración / .env
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
