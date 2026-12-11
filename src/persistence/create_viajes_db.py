"""Creación de la base MySQL sin crear tablas."""

from contextlib import closing

from src.viajes.persistence._common import INITIALIZATION_ERRORS
from .viajes_connection import (
    DATABASE_NAME,
    get_connection,
    get_database_engine,
    get_mariadb_database_name,
    get_server_connection,
)


CREATE_DATABASE_SQL = (
    f"CREATE DATABASE IF NOT EXISTS `{DATABASE_NAME}` "
    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
)


def initialize_database() -> None:
    if get_database_engine() == "sqlite":
        with closing(get_connection()):
            return

    database_name = get_mariadb_database_name()
    create_database_sql = (
        f"CREATE DATABASE IF NOT EXISTS `{database_name}` "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    with closing(get_server_connection()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(create_database_sql)


def main() -> int:
    try:
        initialize_database()
    except INITIALIZATION_ERRORS as error:
        print(f"No se pudo inicializar la base de datos: {error}")
        return 1

    engine = get_database_engine()
    database_name = (
        get_mariadb_database_name() if engine == "mariadb" else "SQLite"
    )
    print(f"Base de datos {database_name!r} preparada. No se crearon tablas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
