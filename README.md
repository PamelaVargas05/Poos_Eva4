# Viajes Aventura

Aplicación académica de gestión de destinos, paquetes turísticos, usuarios y reservas para TI3021 – Programación Orientada a Objetos Seguro (INACAP). Equipo informado por la usuaria: Pamela Vargas y Valentina Arias; la asignación de tareas y aprobaciones del equipo quedan pendientes de confirmar.

## Estado

La aplicación incluye dominio turístico, esquema/DAO MariaDB, autenticación con hash, control de roles y menú de consola. El esquema prepara las cinco tablas relacionadas. La carga opcional de `src/viajes/persistence/seed_demo.py` agrega destinos, paquetes, cuentas y reservas de demostración en una transacción; es repetible, no borra registros y no se ejecuta al iniciar la aplicación.

Las contraseñas de las cuentas demo se solicitan de forma interactiva al cargar por primera vez las cuentas faltantes, se almacenan con el hash PBKDF2-HMAC existente y no se incluyen en el código ni en Git. La inicialización del esquema y la carga demo son comandos independientes.

La implementación previa de EcoTech sigue separada: `src/main.py`, `src/domain/` y los DAO SQLite no se usan como entrada de Viajes Aventura y no fueron modificados.

## Componentes

```text
src/
├── main.py                         Punto de entrada histórico EcoTech
├── viajes_main.py                  Entrada Viajes Aventura
├── viajes/
│   ├── auth.py / passwords.py      Registro, roles y PBKDF2-HMAC
│   ├── cli.py                      Menú de consola
│   ├── domain/                     Usuario, destino, paquete, reserva
│   └── persistence/                Esquema y DAO MariaDB
└── persistence/
    ├── viajes_connection.py        Conexión existente de Viajes
    └── create_viajes_db.py         Inicializador existente (solo base)
```

Modelo relacional y relaciones: [docs/database_model.md](docs/database_model.md). Requerimientos, BPMN, casos de uso y trazabilidad: [docs/requirements.md](docs/requirements.md). UML de clases: [docs/uml.md](docs/uml.md). Decisiones y límites: [docs/decisions.md](docs/decisions.md).

## Configuración

Se conserva la configuración existente: host `127.0.0.1`, puerto `3307`, base `viajes_aventura`, charset `utf8mb4` y collation `utf8mb4_unicode_ci`. La conexión requiere `VIAJES_DB_USER` y `VIAJES_DB_PASSWORD` en el entorno o en `.env` local. El archivo `.env` está ignorado por Git; no lo compartas ni incluyas contraseñas en el código.

Se requiere Python 3.10 o superior. `requirements.txt` declara las dependencias necesarias (`mysql-connector-python` y `python-dotenv`). La cuenta requiere permisos DML (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) para operar. El permiso `CREATE` se necesita al inicializar el esquema.

## Instalación, configuración e inicialización

Desde la raíz del proyecto, en PowerShell, crea el entorno virtual e instala las dependencias:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Configura MariaDB/MySQL para que escuche en `127.0.0.1:3307` y crea una cuenta con permisos sobre `viajes_aventura`. Configura las credenciales localmente. Si aún no tienes un `.env`, copia la plantilla y reemplaza los placeholders solo en ese archivo local. No sobrescribas un `.env` existente ni lo agregues a Git:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Si la base `viajes_aventura` aún no existe, créala con el siguiente comando. Es opcional cuando ya está creada y puede requerir privilegios `CREATE DATABASE`:

```powershell
.\.venv\Scripts\python.exe -B -m src.persistence.create_viajes_db
```

Inicializa idempotentemente las cinco tablas de Viajes Aventura. Este comando requiere permiso `CREATE` en la base y no borra tablas ni registros:

```powershell
.\.venv\Scripts\python.exe -B -m src.viajes.persistence.schema
```

Carga los datos de demostración en un paso separado. La primera vez, el comando solicita dos contraseñas de forma oculta: una para el administrador y otra compartida por los clientes demo. Confirma ambas en la terminal. Si las cuentas ya existen, sus credenciales y datos se conservan; las siguientes ejecuciones no crean duplicados:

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

Las pruebas unitarias/simuladas no usan WampServer, credenciales reales ni modifican bases de datos. Se mantienen las pruebas previas de EcoTech. La integración MariaDB se habilita explícitamente y usa filas de prueba aisladas.

Las cuatro pruebas MariaDB son optativas por defecto. Para ejecutar la suite completa, incluidas las pruebas de integración (requiere MariaDB y credenciales locales), desde PowerShell:

```powershell
$env:VIAJES_RUN_INTEGRATION_TESTS = '1'
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Las pruebas de integración verifican conexión, esquema, CRUD, autenticación, roles, ciclo de reservas y concurrencia del último cupo; sus filas de prueba se limpian por sus identificadores exactos. La carga demo se ejecuta por separado y sus registros permanecen en la base hasta que se gestionen desde la aplicación.

## Documentación de evaluación

- Requerimientos priorizados, casos de uso, BPMN conceptual y trazabilidad: `docs/requirements.md`.
- Diagrama de clases y modelo de datos: `docs/uml.md`, `docs/database_model.md`.
- Product/Sprint Backlog, fases y fechas por confirmar: `docs/development_plan.md`.
- Roles/responsabilidades pendientes de acuerdo: `docs/team_responsibilities.md`.
- Tareas Jira como propuesta, no creadas: `docs/jira_tasks.md`.
- Seguridad y evaluación crítica de asistencia IA: `docs/decisions.md`.

Los documentos de Clase 8 que describen EcoTech se identifican como material histórico. No se inventan validaciones, reuniones, tareas Jira ni evidencias.
