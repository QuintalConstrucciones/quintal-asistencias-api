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
  trabajador {
    int id PK
    string numero_empleado
    string nombre
    string apellido_paterno
    string apellido_materno
    string curp
    string nss
    date fecha_nacimiento
    date fecha_ingreso
    decimal salario_base
    tinyint dia_descanso_1
    tinyint dia_descanso_2
    int categoria_id FK
    int turno_id FK
    int activo
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
 
  categoria {
    int id PK
    string nombre
    string descripcion
    time entrada_horario
    time salida_horario
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
 
  turno {
    int id PK
    string nombre
    time hora_entrada
    time hora_salida
    int tolerancia_minutos
    int cruza_medianoche
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
 
  turno_excepcion {
    int id PK
    int trabajador_id FK
    int turno_id FK
    date fecha_inicio
    date fecha_fin
    string motivo
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
 
  asistencia {
    int id PK
    int trabajador_id FK
    date fecha
    datetime entrada_real
    datetime salida_real
    string clasificacion
    datetime created_at
    datetime deleted_at
  }
 
  actividad {
    int id PK
    int asistencia_id FK
    string descripcion
    datetime created_at
  }
 
  incidencia {
    int id PK
    int trabajador_id FK
    int asistencia_id FK
    date fecha
    string tipo
    decimal porcentaje_pago
    string justificante
    int autorizado_por FK
    string observaciones
    datetime created_at
    datetime deleted_at
  }
 
  importacion_checador {
    int id PK
    datetime fecha_importacion
    string ruta
    int importado_por FK
    int registros_procesados
    int errores
    string estado
    datetime created_at
    datetime deleted_at
  }
 
  registro_checador_raw {
    int id PK
    string numero_registro
    string numero_empleado_raw
    string nombre_raw
    tinyint tipo_asistencia
    datetime fecha_hora
    int procesado
    string resultado
    int importacion_id FK
    int asistencia_id FK
  }
 
  prenomina_periodo {
    int id PK
    date fecha_inicio
    date fecha_fin
    string estado
    int aprobado_por FK
    datetime fecha_aprobacion
    datetime created_at
    datetime updated_at
  }
 
  prenomina_detalle {
    int id PK
    int periodo_id FK
    int trabajador_id FK
    int dias_trabajados
    int retardos
    decimal descuento_retardos
    decimal descuento_faltas
    decimal total_descuentos
    decimal salario_base_snapshot
    decimal total_a_pagar
    int dias_efectivos_pago
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
 
  usuario_sistema {
    int id PK
    string nombre
    string email
    string password
    string rol
    int activo
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }
 
  trabajador }o--|| categoria : "pertenece a"
  trabajador }o--|| turno : "turno base"
  trabajador ||--o{ turno_excepcion : "excepciones"
  turno ||--o{ turno_excepcion : "turno especial"
  trabajador ||--o{ asistencia : "tiene"
  asistencia ||--o| actividad : "registra"
  trabajador ||--o{ incidencia : "padece"
  asistencia ||--o{ incidencia : "modifica"
  importacion_checador ||--o{ registro_checador_raw : "contiene"
  prenomina_periodo ||--o{ prenomina_detalle : "desglosa"
  trabajador ||--o{ prenomina_detalle : "aparece en"
  usuario_sistema ||--o{ importacion_checador : "realiza"
  usuario_sistema ||--o{ prenomina_periodo : "aprueba"
  usuario_sistema ||--o{ incidencia : "autoriza"
  asistencia ||--o{ registro_checador_raw : "originada de"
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