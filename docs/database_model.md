# Modelo de datos — Viajes Aventura

## Motores

La aplicación soporta MariaDB/InnoDB (predeterminado) y SQLite mediante `VIAJES_DB_ENGINE`. Ambos crean las mismas cinco tablas y restricciones funcionales con `CREATE TABLE IF NOT EXISTS`.

| Dato lógico | MariaDB | SQLite |
|---|---|---|
| Identificadores | `BIGINT UNSIGNED AUTO_INCREMENT` | `INTEGER PRIMARY KEY AUTOINCREMENT` |
| Fechas | `DATE` | Texto ISO `YYYY-MM-DD` |
| Fecha/hora de reserva | `TIMESTAMP` | Texto ISO con valor predeterminado `CURRENT_TIMESTAMP` |
| Importes | `DECIMAL(12,2)` / `DECIMAL(14,2)` | Texto decimal exacto, transformado a `Decimal` en dominio |
| Integridad | InnoDB, claves foráneas, checks e índices | Foreign keys habilitadas por conexión, checks e índices |

SQLite guarda su archivo en `VIAJES_SQLITE_PATH` (por defecto `data/viajes_aventura.db`) y crea automáticamente sus directorios. MariaDB usa `VIAJES_DB_HOST`, `VIAJES_DB_PORT`, `VIAJES_DB_NAME`, `VIAJES_DB_USER` y `VIAJES_DB_PASSWORD`.

## Tablas y restricciones

| Tabla | Columnas principales | Integridad |
|---|---|---|
| `users` | `user_id`; `full_name`; `email`; `password_hash`; `role`; `created_at` | Correo único; nombre obligatorio; rol `customer` o `admin`; nunca almacena contraseñas en claro. |
| `destinations` | `destination_id`; `name`; `country`; `description` | Nombre/país únicos en conjunto y obligatorios. |
| `travel_packages` | `package_id`; `name`; `description`; `start_date`; `end_date`; `unit_price`; `available_slots` | Término no anterior al inicio; precio positivo; disponibilidad no negativa. |
| `package_destinations` | `package_id`; `destination_id` | PK compuesta; FK al paquete con `ON DELETE CASCADE`; FK al destino con `ON DELETE RESTRICT`. |
| `reservations` | `reservation_id`; `user_id`; `package_id`; `booked_at`; `travelers`; `unit_price`; `total_price`; `status` | FKs a usuario y paquete con `ON DELETE RESTRICT`; viajeros/precios positivos; estado `confirmed` o `cancelled`; índices de consulta. |

`package_destinations` representa la relación N:M: cada paquete requiere destinos y un destino puede pertenecer a varios paquetes. Cada reserva se asocia a exactamente un usuario y un paquete.

```mermaid
erDiagram
    USERS ||--o{ RESERVATIONS : realiza
    TRAVEL_PACKAGES ||--o{ RESERVATIONS : recibe
    TRAVEL_PACKAGES ||--|{ PACKAGE_DESTINATIONS : incluye
    DESTINATIONS ||--o{ PACKAGE_DESTINATIONS : pertenece
```

## Consistencia de cupos y precios

El dominio centraliza el total en `TravelPackage.calculate_total()` y mantiene los importes como `Decimal`. Los DAO conservan una instantánea del precio por persona al reservar. MariaDB bloquea la fila del paquete con `FOR UPDATE`; SQLite inicia las transacciones de escritura con `BEGIN IMMEDIATE` y espera con `busy_timeout`. En ambos, el descuento y la inserción de reserva son atómicos; una cancelación repone cupos una vez y una reactivación vuelve a validar capacidad.

Los esquemas son idempotentes para tablas ausentes, pero `IF NOT EXISTS` no migra una tabla ya existente con estructura incompatible. Revisar cualquier discrepancia antes de operar sobre una base existente.

Las pruebas SQLite ejercitan esquema, DAO, autenticación, seed, rollback y concurrencia con archivos temporales. Las pruebas MariaDB solo usan una base de pruebas dedicada (`VIAJES_TEST_DB_NAME`, sufijo `_test`); el resultado de integración debe reportarse como omitido/no verificado cuando no se ejecuta en un servidor real.
