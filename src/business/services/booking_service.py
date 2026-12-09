from src.business.models.booking import Booking, Passenger


class BookingService:
    def __init__(self, booking_repository, package_repository):
        self.booking_repo = booking_repository
        self.package_repo = package_repository

    def create_booking(
        self, user_id: int, package_id: int, passengers_data: list
    ) -> tuple[bool, str]:
        """
        Crea una reserva controlando que el paquete tenga cupos disponibles suficientes
        y actualiza automáticamente los cupos restantes.
        """
        if not passengers_data:
            return (
                False,
                "Debe registrar al menos un pasajero para realizar la reserva.",
            )

        # 1. Buscar paquete y verificar cupos disponibles
        packages = self.package_repo.find_all_available()
        target_package = next((p for p in packages if p.id == package_id), None)
        if not target_package:
            return (
                False,
                "El paquete seleccionado no existe o no tiene cupos disponibles.",
            )

        requested_qty = len(passengers_data)
        if not target_package.has_available_slots(requested_qty):
            return (
                False,
                f"Cupos insuficientes. Solicitados: {requested_qty}, Disponibles: {target_package.available_slots}.",
            )

        # 2. Calcular monto total (costo por persona * cantidad de pasajeros)
        total_amount = target_package.total_cost * requested_qty

        # 3. Crear objeto Booking y sus Pasajeros
        new_booking = Booking(
            booking_id=None,
            user_id=user_id,
            package_id=package_id,
            total_amount=total_amount,
        )
        for p_info in passengers_data:
            new_booking.add_passenger(
                Passenger(p_info["full_name"], p_info["passport_id"])
            )

        # 4. Guardar reserva en BD
        saved = self.booking_repo.save(new_booking)
        if not saved:
            return False, "Error al procesar la reserva en la base de datos."

        # 5. Descontar y actualizar cupos disponibles en el paquete
        new_slots = target_package.available_slots - requested_qty
        self.package_repo.update_slots(package_id, new_slots)

        return (
            True,
            f"Reserva #{new_booking.id} realizada exitosamente. Cupos restantes: {new_slots}.",
        )