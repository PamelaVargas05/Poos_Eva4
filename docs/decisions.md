# Decisiones técnicas — Viajes Aventura

## Decisiones implementadas

| ID | Decisión | Justificación |
|---|---|---|
| D-01 | MariaDB predeterminado; SQLite seleccionable con `VIAJES_DB_ENGINE`. | Conserva MariaDB y permite ejecutar persistencia SQLite sin servidor. |
| D-02 | Esquemas específicos por motor, con las mismas entidades, PK/FK/checks e índices. | Usa `IF NOT EXISTS`; inicializar no borra tablas ni registros. |
| D-03 | Tabla puente `package_destinations`. | Modela correctamente la relación N:M entre paquetes y destinos. |
| D-04 | Unidades monetarias `Decimal`; precio total centralizado en `TravelPackage.calculate_total`. | Evita errores de coma flotante y duplicación de la regla. |
| D-05 | DAO separados por entidad, SQL parametrizado y transacciones. | El adaptador normaliza placeholders, filas, errores y valores; mantiene las reglas en dominio/DAO. |
| D-06 | Hash `hashlib.pbkdf2_hmac("sha256")`, 600 000 iteraciones y sal aleatoria de 16 bytes. | Alternativa disponible en biblioteca estándar; evita agregar dependencias. Se usa `hmac.compare_digest` al verificar. |
| D-07 | Registro público crea rol `customer`; bootstrap crea un solo admin. | MariaDB usa `GET_LOCK`; SQLite serializa el bootstrap con `BEGIN IMMEDIATE`. |
| D-08 | `src/viajes_main.py` como punto de entrada de la aplicación. | Mantiene el inicio de Viajes Aventura explícito. |
| D-09 | Pruebas unitarias/SQLite; integración MariaDB separada y optativa. | SQLite usa archivos temporales; MariaDB exige una base de pruebas dedicada con sufijo `_test`. |
| D-10 | Inicialización DDL explícita; el menú solo verifica esquema y usa permisos DML. | Aplica mínimo privilegio después del aprovisionamiento inicial. |

## Protección de información

- Las credenciales de DB continúan en `VIAJES_DB_USER` y `VIAJES_DB_PASSWORD`; no se copiaron ni imprimieron.
- El archivo `.env` no se modificó ni se imprimió. No incluirlo en entregas ni Git.
- Contraseñas de usuarios nunca se guardan en texto plano; PBKDF2 no es cifrado reversible.
- Las consultas usan parámetros; la interfaz oculta mensajes internos de MySQL.
- Las pruebas de integración deben usar filas creadas exclusivamente para la prueba y limpieza/rollback controlados, nunca borrar datos ajenos.

## Uso y evaluación crítica de código generado con IA

Se usó asistencia de IA para proponer/editar módulos y documentación de esta implementación. La salida se trató como código no confiable: se contrastó con la arquitectura local, la configuración establecida y las pruebas ejecutadas. Las pruebas unitarias cubren validación, hash, relaciones, transacciones, errores de integridad y concurrencia SQLite. MariaDB no se considera validado en esta ejecución si no se ejecutan las pruebas contra una base dedicada real.

Limitaciones conocidas que requieren revisión humana: la integración MariaDB requiere servidor y base de pruebas; `CREATE TABLE IF NOT EXISTS` no migra una tabla existente con columnas diferentes; no se completó una demostración autenticada en terminal real, porque `getpass` impide automatizar el inicio de sesión con entrada redirigida; el modelo/rúbrica y diagramas requieren revisión académica. No se afirma aprobación del equipo/docente ni se inventan evidencias.

## Pendientes de confirmar

- La integración MariaDB debe configurarse con `VIAJES_TEST_DB_NAME`, distinta de la base principal y terminada en `_test`.
- Las pruebas SQLite crean archivos temporales y no abren ni modifican la base local predeterminada.
- Revisar si la rúbrica requiere evidencia adicional o una demostración guiada del menú.
- Confirmar alcance y modelo con el equipo y la rúbrica; no hay fechas/Jira verificados.
- No crear dependencias adicionales sin justificar necesidad.
