"""Pruebas de persistencia reales con SQLite en archivos temporales."""

import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from src.persistence.viajes_connection import get_connection
from src.viajes.auth import AuthenticationService
from src.viajes.domain import Destination, Reservation, TravelPackage
from src.viajes.errors import (
    AvailabilityError,
    DuplicateRecordError,
    NotFoundError,
)
from src.viajes.persistence.destination_dao import DestinationDAO
from src.viajes.persistence.package_dao import TravelPackageDAO
from src.viajes.persistence.reservation_dao import ReservationDAO
from src.viajes.persistence.schema import initialize_tables, verify_tables
from src.viajes.persistence import seed_demo as seed_demo_module
from src.viajes.persistence.user_dao import UserDAO


class SQLitePersistenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = (
            Path(self.temporary_directory.name) / "nested" / "viajes.sqlite3"
        )
        self.environment = patch.dict(
            os.environ,
            {
                "VIAJES_DB_ENGINE": "sqlite",
                "VIAJES_SQLITE_PATH": str(self.database_path),
            },
            clear=True,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.addCleanup(self.temporary_directory.cleanup)
        self.connection_factory = get_connection
        initialize_tables(self.connection_factory)

    def _create_user(self) -> int:
        user = AuthenticationService(UserDAO(self.connection_factory)).register(
            "SQLite Client", "sqlite-client@example.test", "Secure Password 123!"
        )
        assert user.user_id is not None
        return user.user_id

    def _create_package(self, destination_id: int, slots: int = 3) -> int:
        start = date.today() + timedelta(days=30)
        package = TravelPackage(
            "SQLite Adventure",
            "A package stored in SQLite",
            start,
            start + timedelta(days=2),
            Decimal("19.90"),
            slots,
            [destination_id],
        )
        return TravelPackageDAO(self.connection_factory).create(package)

    def test_schema_initializes_idempotently_and_verifies_all_tables(self) -> None:
        initialize_tables(self.connection_factory)
        verify_tables(self.connection_factory)
        with closing(self.connection_factory()) as connection:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
            table_names = {row[0] for row in cursor.fetchall()}
            cursor.close()
        self.assertEqual(
            table_names,
            {
                "users",
                "destinations",
                "travel_packages",
                "package_destinations",
                "reservations",
            },
        )

    def test_user_authentication_roles_and_duplicate_handling(self) -> None:
        users = UserDAO(self.connection_factory)
        auth = AuthenticationService(users)
        client = auth.register(
            "SQLite Client", "sqlite-client@example.test", "Secure Password 123!"
        )
        self.assertEqual(auth.login(client.email, "Secure Password 123!").role, "customer")
        with self.assertRaises(PermissionError):
            auth.require_role("admin")
        auth.logout()
        with self.assertRaises(DuplicateRecordError):
            auth.register(
                "Another Client",
                "sqlite-client@example.test",
                "Secure Password 456!",
            )
        with self.assertRaises(ValueError):
            auth.login(client.email, "wrong password")

        admin = auth.bootstrap_admin(
            "SQLite Admin", "sqlite-admin@example.test", "Admin Password 123!"
        )
        self.assertEqual(users.get_by_id(admin.user_id).role, "admin")
        with self.assertRaisesRegex(ValueError, "Ya existe"):
            auth.bootstrap_admin(
                "Second Admin", "sqlite-admin-2@example.test", "Admin Password 456!"
            )

    def test_user_crud_normalizes_email_and_preserves_reservation_restrictions(self) -> None:
        users = UserDAO(self.connection_factory)
        auth = AuthenticationService(users)
        first = auth.register(
            "First User", "first-user@example.test", "Secure Password 123!"
        )
        second = auth.register(
            "Second User", "second-user@example.test", "Secure Password 456!"
        )
        assert first.user_id is not None
        assert second.user_id is not None

        users.update(first.user_id, "Updated User", "UPDATED@example.test")
        self.assertEqual(users.get_by_id(first.user_id).email, "updated@example.test")
        self.assertEqual(
            users.get_credentials_by_email("updated@example.test")[0].full_name,
            "Updated User",
        )
        self.assertEqual(len(users.list_all()), 2)
        with self.assertRaises(DuplicateRecordError):
            users.update(first.user_id, "Updated User", "second-user@example.test")

        destination_id = DestinationDAO(self.connection_factory).create(
            Destination("Reserved User", "Chile")
        )
        package_id = self._create_package(destination_id)
        ReservationDAO(self.connection_factory).create(first.user_id, package_id, 1)
        with self.assertRaisesRegex(ValueError, "reservas asociadas"):
            users.delete(first.user_id)

        users.delete(second.user_id)
        with self.assertRaises(NotFoundError):
            users.get_by_id(second.user_id)
        with self.assertRaises(NotFoundError):
            users.delete(second.user_id)

    def test_destination_package_crud_and_referential_integrity(self) -> None:
        destinations = DestinationDAO(self.connection_factory)
        first = Destination("Puerto Varas", "Chile", "Lagos")
        first_id = destinations.create(first)
        second = Destination("Valdivia", "Chile", "Ríos")
        second_id = destinations.create(second)
        self.assertEqual(destinations.get_by_id(first_id).name, "Puerto Varas")
        with self.assertRaises(DuplicateRecordError):
            destinations.create(Destination("Puerto Varas", "Chile"))

        package_dao = TravelPackageDAO(self.connection_factory)
        start = date.today() + timedelta(days=30)
        package = TravelPackage(
            "Ruta de los lagos",
            "Recorrido por el sur",
            start,
            start + timedelta(days=2),
            Decimal("120.25"),
            5,
            [first_id, second_id],
        )
        package_id = package_dao.create(package)
        self.assertEqual(package_dao.get_by_id(package_id).unit_price, Decimal("120.25"))
        self.assertEqual(
            {destination.destination_id for destination in package_dao.get_destinations(package_id)},
            {first_id, second_id},
        )

        updated = TravelPackage(
            "Ruta actualizada",
            "Descripción actualizada",
            start,
            start + timedelta(days=3),
            Decimal("130.50"),
            7,
            [second_id],
        )
        package_dao.update(package_id, updated)
        current = package_dao.get_by_id(package_id)
        self.assertEqual(current.name, "Ruta actualizada")
        self.assertEqual(current.destination_ids, (second_id,))
        self.assertEqual(current.end_date, start + timedelta(days=3))

        with self.assertRaises(ValueError):
            destinations.delete(second_id)
        package_dao.delete(package_id)
        self.assertEqual(package_dao.list_all(), [])
        destinations.delete(first_id)
        destinations.delete(second_id)
        with self.assertRaises(NotFoundError):
            destinations.get_by_id(first_id)

    def test_reservations_cancel_reactivate_and_preserve_available_slots(self) -> None:
        user_id = self._create_user()
        destination_id = DestinationDAO(self.connection_factory).create(
            Destination("Atacama SQLite", "Chile")
        )
        package_id = self._create_package(destination_id, slots=3)
        packages = TravelPackageDAO(self.connection_factory)
        reservations = ReservationDAO(self.connection_factory)

        reservation = reservations.create(user_id, package_id, 2)
        self.assertEqual(reservation.total_price, Decimal("39.80"))
        self.assertEqual(packages.get_by_id(package_id).available_slots, 1)
        with self.assertRaises(AvailabilityError):
            reservations.create(user_id, package_id, 2)
        self.assertEqual(packages.get_by_id(package_id).available_slots, 1)

        reservations.cancel(reservation.reservation_id)
        self.assertEqual(packages.get_by_id(package_id).available_slots, 3)
        reservations.cancel(reservation.reservation_id)
        self.assertEqual(packages.get_by_id(package_id).available_slots, 3)
        reservations.update_status(reservation.reservation_id, "confirmed")
        self.assertEqual(packages.get_by_id(package_id).available_slots, 1)
        reservations.update_status(reservation.reservation_id, "cancelled")
        self.assertEqual(packages.get_by_id(package_id).available_slots, 3)

    def test_reservation_insert_failure_rolls_back_slot_update(self) -> None:
        user_id = self._create_user()
        destination_id = DestinationDAO(self.connection_factory).create(
            Destination("Rollback SQLite", "Chile")
        )
        package_id = self._create_package(destination_id, slots=2)
        with closing(self.connection_factory()) as connection:
            cursor = connection.cursor()
            cursor.execute(
                "CREATE TRIGGER reject_test_reservation "
                "BEFORE INSERT ON reservations "
                "BEGIN SELECT RAISE(ABORT, 'test failure'); END"
            )
            cursor.close()

        with self.assertRaises(sqlite3.IntegrityError):
            ReservationDAO(self.connection_factory).create(user_id, package_id, 1)
        self.assertEqual(
            TravelPackageDAO(self.connection_factory).get_by_id(package_id).available_slots,
            2,
        )
        self.assertEqual(ReservationDAO(self.connection_factory).list_all(), [])

    def test_concurrent_reservations_cannot_oversell_last_slot(self) -> None:
        user_id = self._create_user()
        destination_id = DestinationDAO(self.connection_factory).create(
            Destination("Concurrent SQLite", "Chile")
        )
        package_id = self._create_package(destination_id, slots=1)
        barrier = Barrier(3)

        def reserve() -> Reservation | AvailabilityError:
            barrier.wait(timeout=10)
            try:
                return ReservationDAO(self.connection_factory).create(
                    user_id, package_id, 1
                )
            except AvailabilityError as error:
                return error

        with ThreadPoolExecutor(max_workers=2) as executor:
            attempts = [executor.submit(reserve) for _ in range(2)]
            barrier.wait(timeout=10)
            outcomes = [attempt.result(timeout=30) for attempt in attempts]

        self.assertEqual(
            sum(isinstance(item, AvailabilityError) for item in outcomes),
            1,
        )
        self.assertEqual(
            sum(not isinstance(item, AvailabilityError) for item in outcomes),
            1,
        )
        self.assertEqual(
            TravelPackageDAO(self.connection_factory).get_by_id(package_id).available_slots,
            0,
        )
        self.assertEqual(len(ReservationDAO(self.connection_factory).list_all()), 1)

    def test_demo_seed_runs_idempotently_against_sqlite(self) -> None:
        def password_reader(prompt: str) -> str:
            if not prompt:
                raise AssertionError("El prompt de contraseña debe estar informado.")
            return "Demo Password 123!"

        first = seed_demo_module.seed_demo(self.connection_factory, password_reader)
        second = seed_demo_module.seed_demo(self.connection_factory, password_reader)
        self.assertEqual(
            first.destinations_created, len(seed_demo_module._DEMO_DESTINATIONS)
        )
        self.assertEqual(first.users_created, len(seed_demo_module._DEMO_USERS))
        self.assertEqual(first.packages_created, len(seed_demo_module._PACKAGE_PLANS))
        self.assertGreater(first.reservations_created, 0)
        self.assertEqual(second.destinations_created, 0)
        self.assertEqual(second.users_created, 0)
        self.assertEqual(second.packages_created, 0)
        self.assertEqual(second.reservations_created, 0)


if __name__ == "__main__":
    unittest.main()
