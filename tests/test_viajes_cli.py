import unittest

from src.viajes.cli import ViajesConsole


class ViajesConsoleMenuTests(unittest.TestCase):
    def setUp(self) -> None:
        self.output: list[str] = []
        self.console = ViajesConsole(output_fn=self.output.append)

    def test_guest_menu_separates_account_options_and_exit(self) -> None:
        self.console._show_guest_menu()

        self.assertIn("SISTEMA DE GESTIÓN DE VIAJES DE AVENTURA", "\n".join(self.output))
        self.assertIn("[ CUENTA Y ACCESO ]", self.output)
        self.assertIn("  1) Iniciar sesión", self.output)
        self.assertIn("  2) Registrar usuario", self.output)
        self.assertIn("[ SISTEMA ]", self.output)
        self.assertIn("  0) Salir", self.output)
        self.assertGreaterEqual(self.output.count("-" * 50), 2)

    def test_customer_menu_shows_only_customer_options_with_existing_numbers(self) -> None:
        self.console._show_authenticated_menu("customer")

        for option in (
            "  1) Consultar destinos",
            "  2) Consultar paquetes",
            "  3) Reservar paquete",
            "  4) Mis reservas",
            "  5) Cancelar una de mis reservas",
            "  0) Cerrar sesión",
        ):
            self.assertIn(option, self.output)
        self.assertNotIn("  6) Crear destino", self.output)
        self.assertNotIn("  14) Consultar usuarios", self.output)

    def test_admin_menu_keeps_admin_options_in_their_existing_numbering(self) -> None:
        self.console._show_authenticated_menu("admin")

        for option in (
            "  6) Crear destino",
            "  7) Modificar destino",
            "  8) Eliminar destino",
            "  9) Crear paquete",
            "  10) Modificar paquete",
            "  11) Eliminar paquete",
            "  12) Todas las reservas",
            "  13) Cambiar estado",
            "  14) Consultar usuarios",
            "  0) Cerrar sesión",
        ):
            self.assertIn(option, self.output)


if __name__ == "__main__":
    unittest.main()
