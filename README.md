# Quintal Control

# Indice
- [Descripción](#descripcion)
- [Tecnologías](#tecnologias)
- [Documentación](#documentacion)
    - [Diagrama Entidad Relación](#diagrama-er)
    - [Estructura](#estructura)

# Descripcion

Este proyecto es una API Rest necesaria para el funcionamiento del software QuintalControl, una app de reportes de asistencia de trabajadores de la empresa Quintal Construcciones.

# Tecnologias

**Base de datos**
- MySQL

---
**Backend**
- Python
    - Fastapi
    - uvicorn

# Ejecución

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

> La documentación se encuentra en /docs

# Flujo de trabajo

El proyecto utiliza una estrategia de ramas estilo **Git Flow simplificado**, con tres niveles:

| Rama             | Propósito                                                                                                                    |
| :--------------- | :--------------------------------------------------------------------------------------------------------------------------- |
| `main`           | Rama de producción / despliegue. Solo recibe merges desde `develop` cuando el código está estable y probado.                 |
| `develop`        | Rama de integración. Todas las ramas de funcionalidad hacen merge aquí antes de llegar a `main`.                             |
| `feature/fun_##` | Una rama por cada funcionalidad listada en el plan de trabajo. Se crean desde `develop` y se fusionan de vuelta a `develop`. |

```mermaid
gitGraph
   commit id: "init"
   branch develop
   checkout develop

   branch feature/fun_01
   checkout feature/fun_01
   commit id: "fun_01: signup"
   checkout develop
   merge feature/fun_01

   branch feature/fun_03
   checkout feature/fun_03
   commit id: "fun_03: login"
   checkout develop
   merge feature/fun_03

   branch feature/fun_07
   checkout feature/fun_07
   commit id: "fun_07: weather"
   checkout develop
   merge feature/fun_07

   checkout main
   merge develop id: "release v1.0"
```

## Comandos de flujo

```bash
# 1. Crear rama de funcionalidad desde develop
git checkout develop
git pull origin develop
git checkout -b feature/fun_01

# 2. Trabajar y hacer commits
git add .
git commit -m "fun_01: implementar endpoint POST /auth/signup"

# 3. Hacer merge hacia develop (via Pull Request en GitHub)
git push origin feature/fun_01

# 4. Cuando develop está estable, merge a main para despliegue
# (solo el Techlead hace merge a main)
```

# Documentacion

## Listado de endpoints

Listado: [Endpoints en Notion](https://www.notion.so/Quintal-36af0e5388c58029891cf94c9b2fee12?source=copy_link)

## Diagrama ER
```mermaid
erDiagram
  trabajador {
    int trabajador_id PK
    string numero_empleado
    string nombre
    string apellido_paterno
    string apellido_materno
    string curp
    string nss
    date fecha_ingreso
    date fecha_nacimiento
    int activo
    int categoria_id FK
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
  categoria {
    int categoria_id PK
    string nombre
    string descripcion
    int activo
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
  turno {
    int turno_id PK
    string nombre
    time hora_entrada
    time hora_salida
    int cruza_medianoche
    int activo
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
  turno_dia_semana {
    int turno_dia_semana_id PK
    int trabajador_id FK
    tinyint dia_semana "null=default 0=dom 1=lun 2=mar 3=mie 4=jue 5=vie 6=sab"
    int turno_id FK
    int es_default "0=excepcion 1=default"
    date fecha_inicio
    date fecha_fin
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
  asistencia {
    int asistencia_id PK
    int trabajador_id FK
    date fecha
    datetime entrada_real
    datetime salida_real
    string estado "puntual|falta|incompleta"
    int tuvo_retardo
    int salio_antes
    string actividad
    datetime created_at
    datetime deleted_at
  }
  incidencia {
    string folio PK
    string tipo "permiso_sin_goce|incapacidad_imss|accidente_trabajo|justificada"
    string observaciones
    datetime created_at
    datetime updated_at
    datetime deleted_at
    int usuario_sistema FK
    int asistencia_id FK
  }
  importacion_checador {
    int importacion_checador_id PK
    datetime fecha_importacion
    string nombre_archivo
    string contenido_archivo
    int importado_por FK
    int registros_procesados
    int duplicados_descartados
    int no_registrados 
    float tiempo_proceso
    datetime created_at
    datetime deleted_at
  }
  registro_checador_raw {
    int registro_checador_raw_id PK
    string numero_registro
    string numero_empleado_raw
    string nombre_raw
    tinyint tipo_asistencia "1=entrada 2=salida"
    datetime fecha_hora
    int procesado "0=pendiente 1=ok 2=error"
    string resultado "procesado|duplicado|empleado_no_encontrado"
    int importacion_id FK
    int asistencia_id "nullable FK a asistencia"
  }
  usuario_sistema {
    int usuario_sistema_id PK
    string nombre
    string email
    string password
    string rol
    int activo
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
  trabajador }o--|| categoria : "pertenece a"
  trabajador ||--o{ turno_dia_semana : "turnos por dia"
  turno ||--o{ turno_dia_semana : "asignado en dia"
  trabajador ||--o{ asistencia : "tiene"
  asistencia ||--o{ incidencia : "modifica"
  importacion_checador ||--o{ registro_checador_raw : "contiene"
  usuario_sistema ||--o{ importacion_checador : "realiza"
  usuario_sistema ||--o{ incidencia : "autoriza"
  asistencia ||--o{ registro_checador_raw : "originada de"
```

# Estructura
```bash
backend/
│
├── app/
│   ├── main.py                  # Punto de entrada de FastAPI
│   │
│   ├── core/                    # Configuración global del proyecto
│   │   ├── config.py            # Variables de entorno/settings
│   │   ├── security.py          # JWT, hashing, auth
│   │   ├── database.py          # Conexión DB
│   │   └── dependencies.py      # Dependencias reutilizables
│   │
│   ├── models/                  # Modelos ORM (SQLAlchemy)
│   │   ├── user_model.py
│   │   └── ...
│   │
│   ├── schemas/                 # Esquemas Pydantic
│   │   ├── user_schema.py
│   │   └── ...
│   │
│   ├── routes/                  # Endpoints/API routers
│   │   ├── user_routes.py
│   │   ├── auth_routes.py
│   │   └── ...
│   │
│   ├── modules/                 # Lógica de negocio
│   │   ├── users/
│   │   │   ├── service.py
│   │   │   ├── repository.py
│   │   │   └── utils.py
│   │   │
│   │   └── auth/
│   │       ├── service.py
│   │       └── repository.py
│   │
│   ├── middleware/              # Middlewares personalizados
│   │   └── auth_middleware.py
│   │
│   ├── utils/                   # Helpers generales
│   │   ├── responses.py
│   │   ├── validators.py
│   │   └── logger.py
│   │
│   └── tests/                   # Tests
│       ├── test_users.py
│       └── ...
│
├── migrations/                  # Alembic
│
├── .env
├── requirements.txt
├── alembic.ini
├── README.md
└── run.py
```