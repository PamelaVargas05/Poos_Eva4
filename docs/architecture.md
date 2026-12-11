# Arquitectura — Viajes Aventura

## Capas

- `src/viajes/domain/`: usuarios, destinos, paquetes, reservas y validaciones; no ejecuta SQL.
- `src/viajes/persistence/`: esquema, DAO por entidad, carga demo y utilidades comunes.
- `src/persistence/viajes_connection.py`: selección del motor, configuración y adaptador SQLite.
- `src/viajes/auth.py`: hash/verificación de contraseñas, registro, sesión y autorización por rol.
- `src/viajes/cli.py`: interfaz de consola para clientes y administradores.
- `src/viajes_main.py`: punto de entrada.

## Selección y abstracción de persistencia

`VIAJES_DB_ENGINE` acepta `mariadb` o `sqlite`; si no se define, selecciona MariaDB. Los DAO reciben una fábrica de conexiones, por lo que comparten las reglas de dominio y las operaciones SQL parametrizadas. El adaptador SQLite traduce `%s` a `?`, adapta fechas/`Decimal`, expone filas indexables por nombre y omite `FOR UPDATE`, que SQLite no soporta. Los errores de integridad de ambos motores se traducen a los mismos errores de aplicación.

MariaDB usa el conector existente, InnoDB y credenciales configuradas mediante variables de entorno. SQLite usa la biblioteca estándar, activa claves foráneas por conexión y crea la carpeta de `VIAJES_SQLITE_PATH` si falta. Las fechas se guardan en formato ISO y los importes como texto decimal para evitar pérdida de precisión.

## Transacciones y concurrencia

- Las operaciones multitabla y cambios de disponibilidad se confirman juntos; ante excepción, los DAO revierten la transacción.
- MariaDB bloquea el paquete con `SELECT ... FOR UPDATE`; el bootstrap admin y la carga demo conservan bloqueos `GET_LOCK`.
- SQLite usa `BEGIN IMMEDIATE` para serializar escritores antes de leer/cambiar cupos. Un `busy_timeout` permite que una segunda conexión espere al escritor activo. El bootstrap y la carga demo usan el mismo bloqueo de escritura en vez de bloqueos advisory.
- Las reservas descuentan cupos con una actualización condicional; cancelarlas los restituye una sola vez y reactivarlas valida nuevamente fecha y disponibilidad.
- MariaDB puede confirmar implícitamente DDL; las tablas se crean de forma idempotente y no se ejecutan migraciones destructivas.

## Seguridad y validación

Las contraseñas continúan usando PBKDF2-HMAC con sal. El registro público solo crea clientes; el bootstrap protegido crea el primer administrador. Las pruebas SQLite usan archivos temporales. Las pruebas MariaDB requieren `VIAJES_TEST_DB_NAME` explícito, distinto de la base configurada y con sufijo `_test`; no deben apuntar a datos reales.

El estado y los resultados de las pruebas ejecutadas se publican en el README. Las pruebas de integración MariaDB se consideran no verificadas si el entorno no dispone de una base de pruebas dedicada y aparecen omitidas.
