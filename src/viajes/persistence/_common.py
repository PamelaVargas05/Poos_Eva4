"""Utilidades compartidas por los DAO para ambos motores."""

import sqlite3
from contextlib import closing, contextmanager
from datetime import date, datetime
from typing import Callable, Generator, Mapping, TypeAlias

import mysql.connector
from mysql.connector.cursor import MySQLCursor, MySQLCursorDict

from src.persistence.viajes_connection import (
    DatabaseConnection,
    SQLiteConnection,
    SQLiteCursor,
)

DatabaseCursor: TypeAlias = MySQLCursor | MySQLCursorDict | SQLiteCursor
ConnectionFactory: TypeAlias = Callable[[], DatabaseConnection]
DatabaseRow: TypeAlias = Mapping[str, object] | sqlite3.Row
INTEGRITY_ERRORS = (mysql.connector.IntegrityError, sqlite3.IntegrityError)
PERSISTENCE_ERRORS = (ConnectionError, mysql.connector.Error, sqlite3.Error)
INITIALIZATION_ERRORS = PERSISTENCE_ERRORS + (RuntimeError, ValueError)


@contextmanager
def database_cursor(
    connection_factory: ConnectionFactory,
    dictionary: bool = False,
) -> Generator[tuple[DatabaseConnection, DatabaseCursor], None, None]:
    with closing(connection_factory()) as connection:
        cursor = (
            connection.cursor()
            if is_sqlite_connection(connection)
            else connection.cursor(dictionary=dictionary)
        )
        with closing(cursor) as cursor:
            yield connection, cursor


def is_sqlite_connection(connection: DatabaseConnection) -> bool:
    return isinstance(connection, SQLiteConnection)


def as_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise RuntimeError("La base de datos devolvió una fecha inválida.")


def as_datetime(value: object) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value)
    raise RuntimeError("La base de datos devolvió una fecha de reserva inválida.")


def rollback(connection: DatabaseConnection) -> None:
    connection.rollback()
