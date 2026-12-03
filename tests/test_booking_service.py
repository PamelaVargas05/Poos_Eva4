import unittest
import sqlite3
from datetime import date
from src.business.models.package import TravelPackage
from src.persistence.repositories.package_repository import PackageRepository
from src.persistence.repositories.booking_repository import BookingRepository
from src.business.services.booking_service import BookingService


class TestBookingService(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        cursor = self.conn.cursor()
        cursor.execute(
            """
            CREATE TABLE packages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                total_cost REAL NOT NULL,
                start_date TEXT,
                end_date TEXT,
                capacity INTEGER NOT NULL,
                available_slots INTEGER NOT NULL,
                is_available INTEGER DEFAULT 1
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE package_destinations (
                package_id INTEGER NOT NULL,
                destination_id INTEGER NOT NULL,
                stop_order INTEGER NOT NULL,
                stage_name TEXT NOT NULL,
                stay_duration_days INTEGER DEFAULT 1,
                PRIMARY KEY (package_id, destination_id)
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                package_id INTEGER NOT NULL,
                booking_date TEXT NOT NULL,
                status TEXT DEFAULT 'confirmada',
                current_stage TEXT DEFAULT 'En preparación',
                total_amount REAL NOT NULL
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE booking_passengers (
                booking_id INTEGER NOT NULL,
                full_name TEXT NOT NULL,
                passport_id TEXT NOT NULL
            );
            """
        )
        self.conn.commit()
        self.pkg_repo = PackageRepository(self.conn)
        self.booking_repo = BookingRepository(self.conn)
        self.service = BookingService(self.booking_repo, self.pkg_repo)

        # Crear paquete inicial con 2 cupos disponibles
        initial_pkg = TravelPackage(
            1,
            "Patagonia Express",
            "Desc",
            200000.0,
            date(2026, 3, 1),
            date(2026, 3, 10),
            capacity=2,
        )
        self.pkg_repo.save(initial_pkg)

    def tearDown(self):
        self.conn.close()

    def test_booking_reduces_available_slots(self):
        """Verifica que al reservar 1 pasajero, los cupos bajen de 2 a 1."""
        passengers = [{"full_name": "Ana Gómez", "passport_id": "12345678-9"}]
        success, msg = self.service.create_booking(
            user_id=10, package_id=1, passengers_data=passengers
        )
        self.assertTrue(success)
        self.assertIn("Cupos restantes: 1", msg)

    def test_booking_fails_when_exceeding_capacity(self):
        """Valida que falle la reserva si se piden más pasajeros que los cupos disponibles."""
        passengers_exceed = [
            {"full_name": "P1", "passport_id": "1"},
            {"full_name": "P2", "passport_id": "2"},
            {"full_name": "P3", "passport_id": "3"},
        ]
        success, msg = self.service.create_booking(
            user_id=10, package_id=1, passengers_data=passengers_exceed
        )
        self.assertFalse(success)
        self.assertIn("Cupos insuficientes", msg)


if __name__ == "__main__":
    unittest.main()