import hashlib
from src.business.models.user import User
from src.persistence.repositories.user_repository import UserRepository


class AuthService:
    def __init__(self, user_repository: UserRepository):
        self.user_repo = user_repository
        self.current_user: User = None

    @staticmethod
    def _hash_password(password: str) -> str:
        """Genera un hash SHA-256 seguro para la contraseña."""
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def register_user(
        self, username: str, password: str, full_name: str, role: str = "customer"
    ) -> tuple[bool, str]:
        """Registra a un cliente o administrador validando credenciales."""
        if not username or not password or not full_name:
            return False, "Todos los campos son obligatorios."
        existing_user = self.user_repo.find_by_username(username)
        if existing_user:
            return False, "El nombre de usuario ya se encuentra registrado."
        hashed_pw = self._hash_password(password)
        new_user = User(
            user_id=None,
            username=username,
            password_hash=hashed_pw,
            full_name=full_name,
            role=role,
        )
        success = self.user_repo.save(new_user)
        if success:
            return True, "Usuario registrado exitosamente."
        return False, "Error al guardar el usuario en la base de datos."

    def login(self, username: str, password: str) -> tuple[bool, str, User]:
        """Autentica las credenciales del usuario."""
        user = self.user_repo.find_by_username(username)
        if not user:
            return False, "Usuario o contraseña incorrectos.", None
        hashed_input = self._hash_password(password)
        if user.password_hash == hashed_input:
            self.current_user = user
            return True, f"Bienvenido/a {user.full_name}.", user
        return False, "Usuario o contraseña incorrectos.", None

    def logout(self):
        """Cierra la sesión activa."""
        self.current_user = None