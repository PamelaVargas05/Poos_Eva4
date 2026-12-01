class User:
    """Clase de dominio que representa a un usuario del sistema."""

    def __init__(
        self,
        user_id: int,
        username: str,
        password_hash: str,
        full_name: str,
        role: str = "customer",
    ):
        self.id = user_id
        self.username = username
        self.password_hash = password_hash
        self.full_name = full_name
        self.role = role.lower()  # 'admin' o 'customer'

    def is_admin(self) -> bool:
        """Verifica si el usuario tiene privilegios de administrador."""
        return self.role == "admin"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "full_name": self.full_name,
            "role": self.role,
        }