import sqlite3
from datetime import datetime
from src.business.models.package import TravelPackage, ItineraryStop


class PackageRepository:
    def __init__(self, connection):
        self.conn = connection

    def save(self, package: TravelPackage) -> bool:
        """
        Guarda un nuevo paquete turístico y sus paradas de itinerario en una transacción de base de datos.
        """
        query_package = """
        INSERT INTO packages (name, description, total_cost, start_date, end_date, capacity, available_slots, is_available)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """
        query_stop = """
        INSERT INTO package_destinations (package_id, destination_id, stop_order, stage_name, stay_duration_days)
        VALUES (?, ?, ?, ?, ?);
        """
        try:
            cursor = self.conn.cursor()
            # 1. Insertar paquete principal
            cursor.execute(
                query_package,
                (
                    package.name,
                    package.description,
                    package.total_cost,
                    package.start_date,
                    package.end_date,
                    package.capacity,
                    package.available_slots,
                    1 if package.is_available else 0,
                ),
            )
            package_id = cursor.lastrowid
            package.id = package_id

            # 2. Insertar paradas del itinerario (M:N)
            for stop in package.stops:
                cursor.execute(
                    query_stop,
                    (
                        package_id,
                        stop.destination_id,
                        stop.stop_order,
                        stop.stage_name,
                        stop.stay_days,
                    ),
                )
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            self.conn.rollback()
            print(f"Error en BD al guardar paquete: {e}")
            return False

    def find_all_available(self) -> list:
        """Devuelve todos los paquetes activos y con cupos disponibles."""
        query = """
        SELECT id, name, description, total_cost, start_date, end_date, capacity, available_slots, is_available
        FROM packages
        WHERE is_available = 1 AND available_slots > 0;
        """
        cursor = self.conn.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()
        packages = []
        for row in rows:
            pkg = TravelPackage(
                package_id=row[0],
                name=row[1],
                description=row[2],
                total_cost=row[3],
                start_date=row[4],
                end_date=row[5],
                capacity=row[6],
                available_slots=row[7],
                is_available=bool(row[8]),
            )
            packages.append(pkg)
        return packages

    def update_slots(self, package_id: int, new_available_slots: int) -> bool:
        """Actualiza los cupos disponibles de un paquete tras una reserva."""
        query = "UPDATE packages SET available_slots = ? WHERE id = ?;"
        try:
            cursor = self.conn.cursor()
            cursor.execute(query, (new_available_slots, package_id))
            self.conn.commit()
            return True
        except sqlite3.Error:
            self.conn.rollback()
            return False