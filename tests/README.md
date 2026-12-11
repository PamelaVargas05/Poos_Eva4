# Pruebas automatizadas

Desde la raíz del proyecto, ejecuta la suite unitaria y SQLite:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

La suite ejercita dominio, autenticación/roles, CLI, DAO, esquema, carga demo y persistencia SQLite. Las pruebas SQLite usan archivos temporales, no necesitan un servidor MariaDB y no modifican la base local predeterminada. Para ejecutar únicamente los ocho casos SQLite:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p "test_viajes_sqlite.py" -v
```

Resultado de la última suite completa: 56 pruebas descubiertas, 52 aprobadas y 4 integraciones MariaDB omitidas. MariaDB no se probó en esa ejecución.

## Integración MariaDB

`tests/integration/test_viajes_mariadb.py` contiene cuatro pruebas end-to-end para conexión/esquema, CRUD, autenticación/roles, reservas, cancelación/reactivación y concurrencia. Para habilitarlas se requiere un servidor real y una base **dedicada**, cuyo nombre termine en `_test` y sea distinto de `VIAJES_DB_NAME`. Las pruebas crean tablas idempotentemente y limpian solo filas identificadas que ellas mismas generaron; aun así, no las ejecutes en bases que contengan información real.

Configura las variables MariaDB localmente (por ejemplo, en `.env`, sin compartirlo), crea antes la base dedicada y luego ejecuta:

```powershell
$env:VIAJES_DB_ENGINE = 'mariadb'
$env:VIAJES_TEST_DB_NAME = 'viajes_aventura_test'
$env:VIAJES_RUN_INTEGRATION_TESTS = '1'
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Si no están habilitadas las pruebas o no hay una base segura configurada, las cuatro integraciones se reportan como omitidas, no como aprobadas.
