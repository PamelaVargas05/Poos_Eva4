# src/business/models/package.py
from datetime import date


class ItineraryStop:
    """Representa una escala u orden de visita en un destino."""

    def __init__(
        self,
        destination_id: int,
        stop_order: int,
        stage_name: str,
        stay_days: int = 1,
    ):
        self.destination_id = destination_id
        self.stop_order = stop_order
        self.stage_name = stage_name
        self.stay_days = stay_days


class TravelPackage:
    """Entidad que representa un paquete turístico con cupos y fechas programadas."""

    def __init__(
        self,
        package_id: int,
        name: str,
        description: str,
        total_cost: float,
        start_date: date,
        end_date: date,
        capacity: int,
        available_slots: int = None,
        is_available: bool = True,
    ):
        self.id = package_id
        self.name = name
        self.description = description
        self.total_cost = total_cost
        self.start_date = start_date
        self.end_date = end_date
        self.capacity = capacity
        self.available_slots = (
            available_slots if available_slots is not None else capacity
        )
        self.is_available = is_available
        self.stops = []

    def add_stop(self, stop: ItineraryStop):
        self.stops.append(stop)

    def has_available_slots(self, requested_qty: int = 1) -> bool:
        """Verifica si el paquete tiene cupos disponibles suficientes."""
        return self.is_available and self.available_slots >= requested_qty