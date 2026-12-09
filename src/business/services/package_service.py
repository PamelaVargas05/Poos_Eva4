# src/business/services/package_service.py
from src.business.models.package import TravelPackage, ItineraryStop


class PackageService:
    def __init__(self, package_repository, destination_repository):
        self.package_repo = package_repository
        self.dest_repo = destination_repository

    def create_package(
        self,
        name: str,
        description: str,
        start_date,
        end_date,
        capacity: int,
        stops_data: list,
    ) -> tuple[bool, str]:
        if len(stops_data) < 2:
            return (
                False,
                "Regla de Negocio: Un paquete debe incluir al menos 2 destinos en su itinerario.",
            )
        if capacity <= 0:
            return False, "La capacidad de cupos debe ser mayor a 0."

        total_cost = 0.0
        stops = []
        for index, stop_info in enumerate(stops_data, start=1):
            dest_id = stop_info["destination_id"]
            dest = self.dest_repo.find_by_id(dest_id)
            if not dest or not dest.is_active:
                return (
                    False,
                    f"El destino con ID {dest_id} no existe o no está activo.",
                )
            total_cost += dest.cost
            stops.append(
                ItineraryStop(
                    destination_id=dest_id,
                    stop_order=index,
                    stage_name=stop_info.get("stage_name", f"Escala {index}"),
                    stay_days=stop_info.get("stay_days", 1),
                )
            )

        new_package = TravelPackage(
            package_id=None,
            name=name,
            description=description,
            total_cost=total_cost,
            start_date=start_date,
            end_date=end_date,
            capacity=capacity,
            available_slots=capacity,
        )
        new_package.stops = stops

        success = self.package_repo.save(new_package)
        if success:
            return (
                True,
                f"Paquete '{name}' creado exitosamente con costo total de ${total_cost:,.2f}.",
            )
        return False, "Error al guardar el paquete en la base de datos."

    def get_available_packages(self) -> list:
        return self.package_repo.find_all_available()