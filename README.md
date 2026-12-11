# Viajes Aventura

Aplicación académica de gestión de destinos, paquetes turísticos, usuarios y reservas para TI3021 – Programación Orientada a Objetos Seguro (INACAP). Equipo informado por la usuaria: Pamela Vargas y Valentina Arias; la asignación de tareas y aprobaciones del equipo quedan pendientes de confirmar.

## Estado

La aplicación incluye dominio turístico, esquema y DAO para MariaDB y SQLite, autenticación con hash, control de roles y menú de consola. Ambos motores implementan las cinco tablas relacionadas. La carga opcional de `src/viajes/persistence/seed_demo.py` agrega destinos, paquetes, cuentas y reservas de demostración en una transacción; es repetible, no borra registros existentes y no se ejecuta al iniciar la aplicación.

Las contraseñas de las cuentas demo se solicitan de forma interactiva al cargar por primera vez las cuentas faltantes, se almacenan con el hash PBKDF2-HMAC existente y no se incluyen en el código ni en Git. La inicialización del esquema y la carga demo son comandos independientes.

## Componentes

```text
src/
├── viajes_main.py                  Entrada Viajes Aventura
├── viajes/
│   ├── auth.py / passwords.py      Registro, roles y PBKDF2-HMAC
│   ├── cli.py                      Menú de consola
│   ├── domain/                     Usuario, destino, paquete, reserva
│   └── persistence/                Esquema y DAO para ambos motores
└── persistence/
    ├── viajes_connection.py        Selección de motor y adaptador SQLite
    └── create_viajes_db.py         Preparación de base/archivo
```

Modelo relacional y relaciones: [docs/database_model.md](docs/database_model.md). Requerimientos, BPMN, casos de uso y trazabilidad: [docs/requirements.md](docs/requirements.md). UML de clases: [docs/uml.md](docs/uml.md). Decisiones y límites: [docs/decisions.md](docs/decisions.md).

## Configuración

MariaDB es el motor predeterminado (`VIAJES_DB_ENGINE=mariadb`), con host `127.0.0.1`, puerto `3307` y base `viajes_aventura` si no se configuran otros valores. Usa `VIAJES_DB_HOST`, `VIAJES_DB_PORT`, `VIAJES_DB_NAME`, `VIAJES_DB_USER` y `VIAJES_DB_PASSWORD`. SQLite se selecciona con `VIAJES_DB_ENGINE=sqlite`; su archivo predeterminado es `data/viajes_aventura.db` y se puede cambiar con `VIAJES_SQLITE_PATH`. SQLite forma parte de Python y no requiere servidor.

Se requiere Python 3.10 o superior. `requirements.txt` declara `mysql-connector-python` para MariaDB y `python-dotenv`; SQLite usa la biblioteca estándar. La cuenta MariaDB requiere permisos DML para operar y `CREATE` para inicializar tablas.

## Instalación, configuración e inicialización

Desde la raíz del proyecto, en PowerShell, crea el entorno virtual e instala las dependencias:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si aún no tienes un `.env`, copia la plantilla y reemplaza los placeholders solo en ese archivo local. No sobrescribas un `.env` existente ni lo agregues a Git:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

#### MariaDB

Selecciona MariaDB y configura el servicio y credenciales. Estos comandos afectan solo el proceso actual de PowerShell; las credenciales pueden mantenerse en el `.env` local:

```powershell
$env:VIAJES_DB_ENGINE = 'mariadb'
$env:VIAJES_DB_HOST = '127.0.0.1'
$env:VIAJES_DB_PORT = '3307'
$env:VIAJES_DB_NAME = 'viajes_aventura'
```

Configura `VIAJES_DB_USER` y `VIAJES_DB_PASSWORD` localmente. Si la base aún no existe, créala (requiere privilegio `CREATE DATABASE`):

```powershell
.\.venv\Scripts\python.exe -B -m src.persistence.create_viajes_db
```

Inicializa idempotentemente las cinco tablas de Viajes Aventura. Este comando requiere permiso `CREATE` en la base y no borra tablas ni registros:

```powershell
.\.venv\Scripts\python.exe -B -m src.viajes.persistence.schema
```

#### SQLite

Selecciona SQLite y configura (opcionalmente) una ruta distinta. Las rutas relativas se resuelven desde la raíz del proyecto; se crean automáticamente las carpetas que falten:

```powershell
$env:VIAJES_DB_ENGINE = 'sqlite'
$env:VIAJES_SQLITE_PATH = 'data\viajes_aventura.db'
.\.venv\Scripts\python.exe -B -m src.persistence.create_viajes_db
.\.venv\Scripts\python.exe -B -m src.viajes.persistence.schema
```

`create_viajes_db` prepara el archivo vacío; `schema` crea las tablas de forma idempotente. El archivo conserva datos entre ejecuciones.

#### Inicio común

La carga demo es opcional, solo para una base local vacía o de prueba. No la ejecutes sobre una base con información real. La primera vez solicita las contraseñas de las cuentas demo de forma oculta:

```powershell
.\.venv\Scripts\python.exe -B -m src.viajes.persistence.seed_demo
```

La cuenta administradora demo es `admin.demo@viajesaventura.local`. Si prefieres crear un administrador propio antes de cargar los datos demo, utiliza el bootstrap; requiere que aún no exista un administrador y solicita la contraseña de forma oculta:

```powershell
.\.venv\Scripts\python.exe -B -m src.viajes_main --bootstrap-admin
```

Inicia la aplicación:

```powershell
.\.venv\Scripts\python.exe -B -m src.viajes_main
```

La aplicación normal solo verifica que el esquema exista, por lo que su cuenta operativa no necesita privilegios DDL permanentes. Si no tiene permiso para inicializar tablas, debe hacerlo una cuenta autorizada. El bootstrap solo funciona si aún no existe un administrador. Solo el administrador puede gestionar destinos/paquetes y consultar usuarios/todas las reservas; el registro normal crea clientes.

Para iniciar sesión como cliente demo, usa `cliente01@viajesaventura.local` (o `cliente02` a `cliente05`) y la contraseña de clientes que elegiste al cargar los datos. No hay contraseñas predeterminadas en el repositorio. Los paquetes requieren al menos un destino y las reservas futuras solo se confirman si hay cupos disponibles.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

La suite incluye los DAO SQLite usando archivos temporales y no requiere MariaDB. Para ejecutar específicamente esos flujos:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p "test_viajes_sqlite.py" -v
```

Para ejecutar toda la suite unitaria:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Las cuatro pruebas MariaDB son optativas. Solo operan sobre `VIAJES_TEST_DB_NAME`, que debe ser una base dedicada, distinta de `VIAJES_DB_NAME` y terminar en `_test`. Créala explícitamente en un servidor/base de pruebas, configura las credenciales y habilita la integración:

```powershell
$env:VIAJES_DB_ENGINE = 'mariadb'
$env:VIAJES_TEST_DB_NAME = 'viajes_aventura_test'
$env:VIAJES_RUN_INTEGRATION_TESTS = '1'
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Las pruebas inicializan las tablas idempotentemente y limpian únicamente filas con IDs generados por ellas. No apuntes esa variable a una base con datos reales. Resultado verificado en esta ejecución: 56 pruebas descubiertas, 52 aprobadas y 4 integraciones MariaDB omitidas; las pruebas SQLite sí se ejecutaron y MariaDB no se considera probado.

## Documentación de evaluación

- Requerimientos priorizados, casos de uso, BPMN conceptual y trazabilidad: `docs/requirements.md`.
- Diagrama de clases y modelo de datos: `docs/uml.md`, `docs/database_model.md`.
- Product/Sprint Backlog, fases y fechas por confirmar: `docs/development_plan.md`.
- Roles/responsabilidades pendientes de acuerdo: `docs/team_responsibilities.md`.
- Tareas Jira como propuesta, no creadas: `docs/jira_tasks.md`.
- Seguridad y evaluación crítica de asistencia IA: `docs/decisions.md`.

No se inventan validaciones, reuniones, tareas Jira ni evidencias.
