"""Conexiones configurables para MariaDB y SQLite."""

import os
import re
import sqlite3
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Sequence

import mysql.connector
from dotenv import load_dotenv
from mysql.connector.connection import MySQLConnection

MYSQL_HOST = "127.0.0.1"
MYSQL_PORT = 3307
DATABASE_NAME = "viajes_aventura"
SQLITE_PATH = "data/viajes_aventura.db"
USER_ENVIRONMENT_VARIABLE = "VIAJES_DB_USER"
PASSWORD_ENVIRONMENT_VARIABLE = "VIAJES_DB_PASSWORD"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


class SQLiteCursor:
    """Adapta los cursores SQLite a la interfaz usada por los DAO."""

    def __init__(self, cursor: sqlite3.Cursor) -> None:
        self._cursor = cursor

    @property
    def lastrowid(self) -> int | None:
        return self._cursor.lastrowid

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    def execute(
        self,
        statement: str,
        parameters: Sequence[Any] | None = None,
    ) -> None:
        statement = _sqlite_statement(statement)
        if parameters is None:
            self._cursor.execute(statement)
        else:
            self._cursor.execute(statement, _sqlite_values(parameters))

    def executemany(
        self,
        statement: str,
        parameters: Iterable[Sequence[Any]],
    ) -> None:
        self._cursor.executemany(
            _sqlite_statement(statement),
            (_sqlite_values(row) for row in parameters),
        )

    def fetchone(self) -> sqlite3.Row | None:
        return self._cursor.fetchone()

    def fetchall(self) -> list[sqlite3.Row]:
        return self._cursor.fetchall()

    def close(self) -> None:
        self._cursor.close()


class SQLiteConnection:
    """Conexión SQLite con transacciones de escritura serializadas."""

    engine = "sqlite"

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def cursor(self) -> SQLiteCursor:
        return SQLiteCursor(self._connection.cursor())

    def start_transaction(self) -> None:
        if not self._connection.in_transaction:
            self._connection.execute("BEGIN IMMEDIATE")

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def close(self) -> None:
        self._connection.close()


DatabaseConnection = MySQLConnection | SQLiteConnection


def _sqlite_statement(statement: str) -> str:
    statement = re.sub(r"%s", "?", statement)
    return re.sub(r"\s+FOR\s+UPDATE\b", "", statement, flags=re.IGNORECASE)


def _sqlite_values(values: Sequence[Any]) -> tuple[Any, ...]:
    adapted: list[Any] = []
    for value in values:
        if isinstance(value, datetime):
            adapted.append(value.isoformat(sep=" "))
        elif isinstance(value, date):
            adapted.append(value.isoformat())
        elif isinstance(value, Decimal):
            adapted.append(format(value, "f"))
        else:
            adapted.append(value)
    return tuple(adapted)


def get_database_engine() -> str:
    engine = os.environ.get("VIAJES_DB_ENGINE", "mariadb").strip().lower()
    if engine not in {"mariadb", "sqlite"}:
        raise ValueError("VIAJES_DB_ENGINE debe ser 'mariadb' o 'sqlite'.")
    return engine


def get_mariadb_database_name() -> str:
    name = os.environ.get("VIAJES_DB_NAME", DATABASE_NAME).strip()
    if not name or re.fullmatch(r"[A-Za-z0-9_]+", name) is None:
        raise ValueError("VIAJES_DB_NAME debe contener solo letras, números y guion bajo.")
    return name


def _mariadb_options(database: str | None) -> dict[str, str | int]:
    missing_variables = [
        variable
        for variable in (USER_ENVIRONMENT_VARIABLE, PASSWORD_ENVIRONMENT_VARIABLE)
        if variable not in os.environ
    ]
    if missing_variables:
        raise RuntimeError(
            "Configura las variables de entorno requeridas: "
            + ", ".join(missing_variables)
            + "."
        )

    username = os.environ[USER_ENVIRONMENT_VARIABLE]
    password = os.environ[PASSWORD_ENVIRONMENT_VARIABLE]
    if not username.strip():
        raise RuntimeError(
            f"La variable {USER_ENVIRONMENT_VARIABLE} no puede estar vacía."
        )

    host = os.environ.get("VIAJES_DB_HOST", MYSQL_HOST).strip()
    try:
        port = int(os.environ.get("VIAJES_DB_PORT", str(MYSQL_PORT)))
    except ValueError as error:
        raise ValueError("VIAJES_DB_PORT debe ser un puerto numérico.") from error
    if not host or not 1 <= port <= 65535:
        raise ValueError("La configuración de host o puerto MariaDB no es válida.")

    options: dict[str, str | int] = {
        "host": host,
        "port": port,
        "charset": "utf8mb4",
        "collation": "utf8mb4_unicode_ci",
        "user": username,
        "password": password,
        "connection_timeout": 10,
    }
    if database is not None:
        options["database"] = database
    return options


def _open_mariadb_connection(database: str | None) -> MySQLConnection:
    options = _mariadb_options(database)
    try:
        return mysql.connector.connect(**options)
    except mysql.connector.Error as error:
        error_code = (
            f" (error MySQL {error.errno})" if error.errno is not None else ""
        )
        host = str(options["host"])
        port = int(options["port"])
        raise ConnectionError(
            f"No se pudo conectar con MariaDB en {host}:{port}{error_code}."
        ) from error


def _open_sqlite_connection() -> SQLiteConnection:
    configured_path = Path(os.environ.get("VIAJES_SQLITE_PATH", SQLITE_PATH)).expanduser()
    database_path = (
        configured_path
        if configured_path.is_absolute()
        else PROJECT_ROOT / configured_path
    )
    connection: sqlite3.Connection | None = None
    try:
        if str(database_path) != ":memory:":
            database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(
            str(database_path),
            timeout=10,
            isolation_level=None,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
    except (OSError, sqlite3.Error) as error:
        if connection is not None:
            connection.close()
        raise ConnectionError("No se pudo abrir la base SQLite configurada.") from error
    assert connection is not None
    return SQLiteConnection(connection)


def get_connection() -> DatabaseConnection:
    if get_database_engine() == "sqlite":
        return _open_sqlite_connection()
    return _open_mariadb_connection(get_mariadb_database_name())


def get_server_connection() -> MySQLConnection:
    return _open_mariadb_connection(None)


def get_test_connection() -> MySQLConnection:
    test_database = os.environ.get("VIAJES_TEST_DB_NAME", "").strip()
    if (
        not test_database.endswith("_test")
        or test_database == get_mariadb_database_name()
        or re.fullmatch(r"[A-Za-z0-9_]+", test_database) is None
    ):
        raise RuntimeError(
            "Configura VIAJES_TEST_DB_NAME con el nombre de una base dedicada "
            "que termine en '_test' y sea distinta de VIAJES_DB_NAME."
        )
    return _open_mariadb_connection(test_database)
