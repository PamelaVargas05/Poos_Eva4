

class Destination:
    """Clase de dominio que representa a un Destino Turístico."""

    def __init__(
        self,
        destination_id: int,
        name: str,
        country: str,
        cost: float,
        is_active: bool = True,
    ):
        self.id = destination_id
        self.name = name
        self.country = country
        self.cost = cost
        self.is_active = is_active

    def retire(self):
        """Desactiva o retira lógicamente el destino conservando el registro histórico."""
        self.is_active = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "country": self.country,
            "cost": self.cost,
            "is_active": self.is_active,
        }