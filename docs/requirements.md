# Requerimientos — Viajes Aventura

## Alcance y priorización

| Prioridad | Alcance |
|---|---|
| Alta | Usuarios/roles, autenticación, destinos, paquetes y relación con destinos, reservas seguras y disponibilidad, persistencia seleccionable MariaDB/SQLite. |
| Media | Consultas por usuario, historial y cambios de estado; pruebas automatizadas y documentación evaluable. |
| Baja | Funciones adicionales no solicitadas (pagos, notificaciones, integración externa): fuera de alcance y pendientes de confirmar. |

## Requerimientos funcionales

| ID | Requerimiento | Prioridad | Estado local |
|---|---|---|---|
| RF-01 | Registrar clientes e iniciar/cerrar sesión con correo y contraseña. | Alta | Implementado; autenticación y CRUD de usuario probados con SQLite temporal. Integración MariaDB no ejecutada en esta validación. |
| RF-02 | Almacenar credenciales como hash PBKDF2-HMAC con sal aleatoria; nunca texto plano. | Alta | Implementado y probado unitariamente. |
| RF-03 | Crear, listar, buscar, modificar y eliminar destinos, evitando duplicados y eliminación referenciada. | Alta | CRUD y restricciones probados con SQLite temporal; MariaDB pendiente de integración. |
| RF-04 | Crear, listar, buscar, modificar y eliminar paquetes con fechas, precio, disponibilidad y uno o más destinos. | Alta | CRUD, relación N:M y validación probados con SQLite temporal; MariaDB pendiente de integración. |
| RF-05 | Reservar paquetes existentes para usuarios existentes, descontando disponibilidad de manera atómica. | Alta | Reserva, rollback, cupos y concurrencia probados en SQLite temporal; MariaDB pendiente de integración. |
| RF-06 | Consultar reservas propias; administración puede consultar todas y cambiar estados. | Media | Consultas y permisos implementados; pruebas unitarias/SQLite; MariaDB pendiente de integración. |
| RF-07 | Cancelar/reabrir reservas solo si el estado y la disponibilidad lo permiten; reponer cupos al cancelar. | Alta | Cancelación y reactivación probadas con SQLite temporal; MariaDB pendiente de integración. |
| RF-08 | Ofrecer administración de destinos, paquetes y usuarios solo al rol `admin`. | Alta | Roles y bootstrap admin probados con SQLite temporal; MariaDB pendiente de integración. |
| RF-09 | Crear tablas turísticas sin borrar tablas ni registros existentes. | Alta | Esquema SQLite idempotente probado; MariaDB requiere validación de integración. |

## Requerimientos no funcionales

| ID | Requerimiento | Prioridad | Criterio |
|---|---|---|---|
| RNF-01 | MariaDB predeterminado o SQLite seleccionable; MariaDB usa InnoDB/`utf8mb4`. | Alta | SQLite ejecutado con archivo temporal. MariaDB no probado en esta validación. |
| RNF-02 | Consultas parametrizadas y transacciones en operaciones multitabla. | Alta | Placeholders adaptados; commits/rollbacks probados en SQLite y mocks MariaDB. |
| RNF-03 | Separación de dominio, persistencia, autenticación e interfaz. | Alta | Paquete `src/viajes/`; entry point separado. |
| RNF-04 | Errores de interfaz sin exponer detalles de DB ni credenciales. | Alta | Mensajes genéricos para errores del conector y autenticación. |
| RNF-05 | Entradas validadas; fechas con ISO-8601; precios `Decimal`; integridad por FKs/checks. | Alta | Dominio y esquema. |
| RNF-06 | Credenciales de conexión solo en variables de entorno/local `.env`; nunca imprimir secretos. | Alta | Variables configurables; `.env` local no se modificó ni se imprimió; excepción simulada no expone secretos. |
| RNF-07 | No introducir dependencias de hashing adicionales. | Media | Hash de contraseña de la biblioteca estándar. |
| RNF-08 | Pruebas unitarias no destruyen ni alteran bases reales. | Alta | SQLite usa archivos temporales; integración MariaDB exige base dedicada distinta y sufijo `_test`. |

## Historias de usuario

| ID | Historia | Aceptación | Prioridad |
|---|---|---|---|
| HU-01 | Como cliente quiero registrar una cuenta e iniciar sesión para gestionar mis viajes. | Correo único; contraseña no se almacena en claro; error de autenticación genérico. | Alta |
| HU-02 | Como administrador quiero administrar destinos y paquetes para ofrecer viajes actualizados. | CRUD, relaciones de destinos y restricciones de integridad. | Alta |
| HU-03 | Como cliente quiero reservar un paquete para las personas de mi grupo. | Solo paquete futuro; cupos suficientes; precio total y snapshot almacenados. | Alta |
| HU-04 | Como cliente quiero ver y cancelar mis reservas. | No puedo ver/modificar reservas ajenas; cancelación restaura cupos una sola vez. | Alta |
| HU-05 | Como administrador quiero consultar y cambiar el estado de reservas. | Reapertura valida fechas y disponibilidad; historial preservado. | Media |

Los resultados actuales de la suite completa, incluidos los tests de SQLite y las integraciones MariaDB omitidas o ejecutadas, se registran en el README. No se debe presentar una integración MariaDB como aprobada si no se ejecutó contra una base dedicada real.

## Diagrama de casos de uso

```mermaid
flowchart LR
    Cliente([Cliente])
    Admin([Administrador])
    Auth((Registrarse / iniciar y cerrar sesión))
    Browse((Consultar destinos y paquetes))
    Book((Reservar paquete))
    Own((Consultar / cancelar reservas propias))
    Manage((Administrar destinos y paquetes))
    All((Consultar reservas y usuarios))
    Status((Cambiar estado de reserva))
    Cliente --> Auth
    Cliente --> Browse
    Cliente --> Book
    Cliente --> Own
    Admin --> Auth
    Admin --> Browse
    Admin --> Manage
    Admin --> All
    Admin --> Status
```

## Flujo BPMN simplificado: reserva

El diagrama es una vista de proceso para evaluación/documentación, no un archivo BPMN 2.0 ejecutable.

```mermaid
flowchart TD
    Start((Inicio))
    Login[Cliente inicia sesión]
    Select[Selecciona paquete y viajeros]
    Check{Paquete existe, futuro y con cupos}
    Reject[Informar indisponibilidad]
    Tx[Transacción: bloquear paquete, descontar cupos e insertar reserva]
    Commit{Transacción confirmada}
    Error[Rollback e informar error]
    Confirm[Mostrar total y número de reserva]
    End((Fin))
    Start --> Login --> Select --> Check
    Check -- No --> Reject --> End
    Check -- Sí --> Tx --> Commit
    Commit -- No --> Error --> End
    Commit -- Sí --> Confirm --> End
```

## Trazabilidad de requerimientos y diagramas

| Requerimientos | Caso de uso | Proceso | Modelo/tabla | Código/pruebas |
|---|---|---|---|---|
| RF-01, RF-02, RF-08; RNF-04, RNF-06 | Sesión / administración | Inicio de sesión en BPMN | `User`, `users` | `auth.py`, `user_dao.py`, pruebas auth |
| RF-03, RF-04 | Administrar destinos y paquetes | Administración (pendiente de diagrama detallado) | `Destination`, `TravelPackage`, `package_destinations` | DAO de destinos/paquetes |
| RF-05, RF-07 | Reservar / cancelar / cambiar estado | BPMN reserva | `Reservation`, `reservations` | `reservation_dao.py`, pruebas DAO |
| RF-09, RNF-01, RNF-02, RNF-05 | Todas las acciones persistentes | Reserva | Modelo relacional | `schema.py`, pruebas de esquema |

Las tareas de confirmación del caso y validación del equipo/docente, si son requeridas, siguen pendientes; no se atribuye aprobación inexistente.
