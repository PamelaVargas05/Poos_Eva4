import unittest
import sqlite3
import hashlib
from src.persistence.repositories.user_repository import UserRepository
from src.business.services.auth_service import AuthService


class TestAuthService(unittest.TestCase):
    def setUp(self):
        """Crea una base de datos en memoria para ejecutar pruebas aisladas."""
        self.conn = sqlite3.connect(":memory:")
        cursor = self.conn.cursor()
        cursor.execute(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT DEFAULT 'customer'
            );
            """
        )
        self.conn.commit()
        self.user_repo = UserRepository(self.conn)
        self.auth_service = AuthService(self.user_repo)

    def tearDown(self):
        """Cierra la conexión tras cada prueba."""
        self.conn.close()

    def test_register_user_success(self):
        """Prueba el registro correcto de un cliente."""
        success, msg = self.auth_service.register_user(
            "juan_perez", "Clave123!", "Juan Pérez", role="customer"
        )
        self.assertTrue(success)
        self.assertIn("exitosamente", msg)

    def test_password_is_hashed(self):
        """Verifica que la contraseña NO se guarde en texto plano en la BD (RNF-01)."""
        raw_password = "SecretPassword123"
        self.auth_service.register_user(
            "maria_admin", raw_password, "María Admin", role="admin"
        )
        user = self.user_repo.find_by_username("maria_admin")
        self.assertNotEqual(user.password_hash, raw_password)
        # Verificar hash SHA-256 esperado
        expected_hash = hashlib.sha256(raw_password.encode("utf-8")).hexdigest()
        self.assertEqual(user.password_hash, expected_hash)

    def test_duplicate_username_fails(self):
        """Valida que no se permitan nombres de usuario duplicados."""
        self.auth_service.register_user("cliente1", "clave1", "Cliente Uno")
        success, msg = self.auth_service.register_user(
            "cliente1", "clave2", "Otro Cliente"
        )
        self.assertFalse(success)
        self.assertIn("ya se encuentra registrado", msg)

    def test_login_invalid_password(self):
        """Verifica que el ingreso con clave errónea falle limpiamente."""
        self.auth_service.register_user("user_test", "Correcta123", "User Test")
        success, msg, user = self.auth_service.login("user_test", "Erronea123")
        self.assertFalse(success)
        self.assertIsNone(user)

def test_role_permission_check(self):
    """Verifica el control de permisos entre cliente y administrador."""
    # 1. Caso Cliente: Registrar e iniciar sesión
    self.auth_service.register_user(
        "cliente_ro", "pass", "Cliente Normal", role="customer"
    )
    self.auth_service.login("cliente_ro", "pass")
    self.assertFalse(self.auth_service.check_permission("admin"))

    # 2. Caso Administrador: Cerrar sesión anterior, registrar admin e iniciar sesión
    self.auth_service.logout()
    self.auth_service.register_user(
        "admin_rw", "pass", "Admin", role="admin"
    )
    self.auth_service.login("admin_rw", "pass")
    self.assertTrue(self.auth_service.check_permission("admin"))

if __name__ == "__main__":
    unittest.main()