from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings

# Create engine for PostgreSQL (NeonDb)
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True  # Important for cloud database connections like Neon to drop stale connections
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    """
    Clase base para todos los modelos ORM del sistema
    """
    pass

def get_db():
    """
    Dependencia de FastAPI para obtener la sesión de base de datos
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
