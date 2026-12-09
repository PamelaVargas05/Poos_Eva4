# tests/test_package_service.py
import unittest
import sqlite3
from datetime import date
from src.business.models.destination import Destination
from src.persistence.repositories.package_repository import PackageRepository
from src.business.services.package_service import PackageService


class DummyDestinationRepository:
    """Repositorio simulado de destinos para pruebas unitarias aisladas."""

    def __init__(self):
        self.destinations = {
            1: Destination(1, "Torres del Paine", "Chile", 150000.0, is_active=True),
            2: Destination(2, "Bariloche", "Argentina", 120000.0, is_active=True),
        }

    def find_by_id(self, dest_id):
        return self.destinations.get(dest_id)


class TestPackageService(unittest.TestCase):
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
        self.conn.commit()
        self.pkg_repo = PackageRepository(self.conn)
        self.dest_repo = DummyDestinationRepository()
        self.service = PackageService(self.pkg_repo, self.dest_repo)

    def tearDown(self):
        self.conn.close()

    def test_create_package_requires_at_least_two_destinations(self):
        """Valida que falle la creación si el itinerario tiene menos de 2 destinos."""
        single_stop = [
            {"destination_id": 1, "stage_name": "Chile", "stay_days": 2}
        ]
        success, msg = self.service.create_package(
            "Express Patagonia",
            "Viaje rápido",
            date(2026, 1, 1),
            date(2026, 1, 5),
            capacity=10,
            stops_data=single_stop,
        )
        self.assertFalse(success)
        self.assertIn("al menos 2 destinos", msg)

    def test_create_package_success_and_cost_calculation(self):
        """Verifica la creación exitosa y suma correcta del costo de los destinos (150.000 + 120.000)."""
        valid_stops = [
            {"destination_id": 1, "stage_name": "Inicio Chile", "stay_days": 3},
            {"destination_id": 2, "stage_name": "Cruce Argentina", "stay_days": 2},
        ]
        success, msg = self.service.create_package(
            "Ruta Trasandina",
            "Circuito completo",
            date(2026, 2, 10),
            date(2026, 2, 20),
            capacity=15,
            stops_data=valid_stops,
        )
        self.assertTrue(success)
        self.assertIn("270,000", msg)


if __name__ == "__main__":
    unittest.main()