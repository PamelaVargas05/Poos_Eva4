from datetime import datetime


class Passenger:
    """Representa a un pasajero registrado en una reserva."""

    def __init__(self, full_name: str, passport_id: str):
        self.full_name = full_name
        self.passport_id = passport_id


class Booking:
    """Entidad que representa una reserva realizada por un cliente."""

    def __init__(
        self,
        booking_id: int,
        user_id: int,
        package_id: int,
        booking_date: datetime = None,
        status: str = "confirmada",
        current_stage: str = "En preparación",
        total_amount: float = 0.0,
    ):
        self.id = booking_id
        self.user_id = user_id
        self.package_id = package_id
        self.booking_date = booking_date or datetime.now()
        self.status = status
        self.current_stage = current_stage
        self.total_amount = total_amount
        self.passengers = []  # Lista de objetos Passenger

    def add_passenger(self, passenger: Passenger):
        self.passengers.append(passenger)

    def passenger_count(self) -> int:
        return len(self.passengers)