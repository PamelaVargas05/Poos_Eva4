"""Pruebas unitarias simuladas para la persistencia MySQL de Viajes Aventura."""

import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

import mysql.connector

from src.persistence import viajes_connection
from src.persistence.create_viajes_db import (
    CREATE_DATABASE_SQL,
    initialize_database,
)
from src.persistence.viajes_connection import get_connection, get_server_connection


class ViajesConnectionTests(unittest.TestCase):
    def test_get_connection_uses_mysql_options_and_environment_credentials(
        self,
    ) -> None:
        connection = Mock()
        credentials = {
            viajes_connection.USER_ENVIRONMENT_VARIABLE: "unit-test-user",
            viajes_connection.PASSWORD_ENVIRONMENT_VARIABLE: "unit-test-password",
        }
        with patch.dict(os.environ, credentials, clear=True):
            with patch.object(
                viajes_connection.mysql.connector,
                "connect",
                return_value=connection,
            ) as connect:
                result = get_connection()

        self.assertIs(result, connection)
        connect.assert_called_once_with(
            host="127.0.0.1",
            port=3307,
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci",
            user="unit-test-user",
            password="unit-test-password",
            connection_timeout=10,
            database="viajes_aventura",
        )

    def test_mariadb_options_can_be_configured_without_exposing_credentials(self) -> None:
        connection = Mock()
        configuration = {
            "VIAJES_DB_ENGINE": "mariadb",
            "VIAJES_DB_HOST": "db.example.test",
            "VIAJES_DB_PORT": "3310",
            "VIAJES_DB_NAME": "adventure_test",
            viajes_connection.USER_ENVIRONMENT_VARIABLE: "test-user",
            viajes_connection.PASSWORD_ENVIRONMENT_VARIABLE: "test-password",
        }
        with patch.dict(os.environ, configuration, clear=True):
            with patch.object(
                viajes_connection.mysql.connector,
                "connect",
                return_value=connection,
            ) as connect:
                self.assertIs(get_connection(), connection)

        self.assertEqual(connect.call_args.kwargs["host"], "db.example.test")
        self.assertEqual(connect.call_args.kwargs["port"], 3310)
        self.assertEqual(connect.call_args.kwargs["database"], "adventure_test")

    def test_sqlite_selection_creates_parent_directory_and_adapts_queries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "nested" / "viajes.sqlite3"
            configuration = {
                "VIAJES_DB_ENGINE": "sqlite",
                "VIAJES_SQLITE_PATH": str(path),
            }
            with patch.dict(os.environ, configuration, clear=True):
                connection = get_connection()
                try:
                    cursor = connection.cursor()
                    cursor.execute("SELECT %s AS value", (17,))
                    self.assertEqual(cursor.fetchone()["value"], 17)
                    cursor.execute("PRAGMA foreign_keys")
                    self.assertEqual(cursor.fetchone()[0], 1)
                    cursor.close()
                finally:
                    connection.close()

            self.assertTrue(path.is_file())

    def test_sqlite_does_not_require_mariadb_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            configuration = {
                "VIAJES_DB_ENGINE": "sqlite",
                "VIAJES_SQLITE_PATH": str(Path(temporary_directory) / "db.sqlite3"),
            }
            with patch.dict(os.environ, configuration, clear=True):
                connection = get_connection()
                connection.close()

    def test_test_connection_refuses_main_database_and_uses_test_database(self) -> None:
        unsafe_configuration = {
            "VIAJES_DB_NAME": "viajes_aventura",
            "VIAJES_TEST_DB_NAME": "viajes_aventura",
            viajes_connection.USER_ENVIRONMENT_VARIABLE: "test-user",
            viajes_connection.PASSWORD_ENVIRONMENT_VARIABLE: "test-password",
        }
        with patch.dict(os.environ, unsafe_configuration, clear=True):
            with patch.object(viajes_connection.mysql.connector, "connect") as connect:
                with self.assertRaisesRegex(RuntimeError, "VIAJES_TEST_DB_NAME"):
                    viajes_connection.get_test_connection()
        connect.assert_not_called()

        safe_configuration = {
            **unsafe_configuration,
            "VIAJES_TEST_DB_NAME": "viajes_aventura_test",
        }
        connection = Mock()
        with patch.dict(os.environ, safe_configuration, clear=True):
            with patch.object(
                viajes_connection.mysql.connector,
                "connect",
                return_value=connection,
            ) as connect:
                self.assertIs(viajes_connection.get_test_connection(), connection)
        self.assertEqual(
            connect.call_args.kwargs["database"],
            "viajes_aventura_test",
        )

    def test_mariadb_is_default_and_invalid_engine_is_rejected(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(viajes_connection.get_database_engine(), "mariadb")

        with patch.dict(os.environ, {"VIAJES_DB_ENGINE": "oracle"}, clear=True):
            with self.assertRaisesRegex(ValueError, "VIAJES_DB_ENGINE"):
                viajes_connection.get_database_engine()

    def test_missing_credentials_are_reported_without_connecting(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with patch.object(
                viajes_connection.mysql.connector, "connect"
            ) as connect:
                with self.assertRaisesRegex(
                    RuntimeError, "VIAJES_DB_USER, VIAJES_DB_PASSWORD"
                ):
                    get_connection()

        connect.assert_not_called()

    def test_server_connection_omits_database_name(self) -> None:
        connection = Mock()
        credentials = {
            viajes_connection.USER_ENVIRONMENT_VARIABLE: "unit-test-user",
            viajes_connection.PASSWORD_ENVIRONMENT_VARIABLE: "unit-test-password",
        }
        with patch.dict(os.environ, credentials, clear=True):
            with patch.object(
                viajes_connection.mysql.connector,
                "connect",
                return_value=connection,
            ) as connect:
                self.assertIs(get_server_connection(), connection)

        self.assertNotIn("database", connect.call_args.kwargs)

    def test_connection_errors_are_reported_without_credentials(self) -> None:
        credentials = {
            viajes_connection.USER_ENVIRONMENT_VARIABLE: "unit-test-user",
            viajes_connection.PASSWORD_ENVIRONMENT_VARIABLE: "secret-for-test",
        }
        with patch.dict(os.environ, credentials, clear=True):
            with patch.object(
                viajes_connection.mysql.connector,
                "connect",
                side_effect=mysql.connector.Error(
                    errno=1045, msg="Access denied"
                ),
            ):
                with self.assertRaises(ConnectionError) as raised:
                    get_connection()

        self.assertNotIn("secret-for-test", str(raised.exception))
        self.assertIn("1045", str(raised.exception))


class ViajesDatabaseInitializerTests(unittest.TestCase):
    def test_initializer_creates_database_without_creating_tables(self) -> None:
        connection = Mock()
        cursor = Mock()
        connection.cursor.return_value = cursor

        with patch.dict(os.environ, {}, clear=True):
            with patch(
                "src.persistence.create_viajes_db.get_database_engine",
                return_value="mariadb",
            ):
                with patch(
                    "src.persistence.create_viajes_db.get_server_connection",
                    return_value=connection,
                ):
                    initialize_database()

        cursor.execute.assert_called_once_with(CREATE_DATABASE_SQL)
        self.assertIn("CREATE DATABASE IF NOT EXISTS", CREATE_DATABASE_SQL)
        self.assertIn(
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci",
            CREATE_DATABASE_SQL,
        )
        self.assertNotIn("CREATE TABLE", CREATE_DATABASE_SQL)
        cursor.close.assert_called_once_with()
        connection.close.assert_called_once_with()

    def test_initializer_closes_resources_when_creation_fails(self) -> None:
        connection = Mock()
        cursor = Mock()
        cursor.execute.side_effect = mysql.connector.Error("permiso insuficiente")
        connection.cursor.return_value = cursor

        with patch.dict(os.environ, {}, clear=True):
            with patch(
                "src.persistence.create_viajes_db.get_database_engine",
                return_value="mariadb",
            ):
                with patch(
                    "src.persistence.create_viajes_db.get_server_connection",
                    return_value=connection,
                ):
                    with self.assertRaises(mysql.connector.Error):
                        initialize_database()

        cursor.close.assert_called_once_with()
        connection.close.assert_called_once_with()

    def test_sqlite_initializer_creates_file_without_tables(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "nested" / "viajes.sqlite3"
            with patch.dict(
                os.environ,
                {
                    "VIAJES_DB_ENGINE": "sqlite",
                    "VIAJES_SQLITE_PATH": str(path),
                },
                clear=True,
            ):
                initialize_database()

            self.assertTrue(path.is_file())
            with closing(sqlite3.connect(path)) as connection:
                tables = connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            self.assertEqual(tables, [])


if __name__ == "__main__":
    unittest.main()
