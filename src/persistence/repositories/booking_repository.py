# src/persistence/repositories/booking_repository.py
import sqlite3
from src.business.models.booking import Booking


class BookingRepository:
    def __init__(self, connection):
        self.conn = connection

    def save(self, booking: Booking) -> bool:
        """Guarda la reserva y sus pasajeros en la base de datos."""
        query_booking = """
        INSERT INTO bookings (user_id, package_id, booking_date, status, current_stage, total_amount)
        VALUES (?, ?, ?, ?, ?, ?);
        """
        query_passenger = """
        INSERT INTO booking_passengers (booking_id, full_name, passport_id)
        VALUES (?, ?, ?);
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                query_booking,
                (
                    booking.user_id,
                    booking.package_id,
                    booking.booking_date.strftime("%Y-%m-%d %H:%M:%S"),
                    booking.status,
                    booking.current_stage,
                    booking.total_amount,
                ),
            )
            booking_id = cursor.lastrowid
            booking.id = booking_id

            for p in booking.passengers:
                cursor.execute(
                    query_passenger, (booking_id, p.full_name, p.passport_id)
                )

            self.conn.commit()
            return True
        except sqlite3.Error as e:
            self.conn.rollback()
            print(f"Error en BD al guardar reserva: {e}")
            return False

    def update_stage(self, booking_id: int, new_stage: str) -> bool:
        """Actualiza el estado o etapa del viaje registrado (Hito 3 - Seguimiento)."""
        query = "UPDATE bookings SET current_stage = ? WHERE id = ?;"
        try:
            cursor = self.conn.cursor()
            cursor.execute(query, (new_stage, booking_id))
            self.conn.commit()
            return True
        except sqlite3.Error:
            self.conn.rollback()
            return False