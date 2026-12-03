import unittest
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import Mock, patch

from src.viajes.passwords import is_password_hash
from src.viajes.persistence import seed_demo


class DemoSeedTests(unittest.TestCase):
    def test_new_demo_accounts_store_password_hashes(self) -> None:
        missing_users = [
            ("Administración Demo", "admin.demo@viajesaventura.local", "admin"),
            ("Camila Rojas", "cliente01@viajesaventura.local", "customer"),
        ]
        password_reader = Mock(
            side_effect=[
                "Admin secret 123!",
                "Admin secret 123!",
                "Customer secret 123!",
                "Customer secret 123!",
            ]
        )

        hashes = seed_demo._password_hashes_for_missing_users(
            missing_users, password_reader
        )

        self.assertEqual(set(hashes), {email for _, email, _ in missing_users})
        self.assertTrue(all(is_password_hash(value) for value in hashes.values()))
        self.assertNotIn("Admin secret 123!", str(hashes))
        self.assertNotIn("Customer secret 123!", str(hashes))

    def test_existing_demo_users_are_reused_without_updates(self) -> None:
        cursor = Mock()
        cursor.fetchall.side_effect = [
            [(index, role)]
            for index, (_, _, role) in enumerate(seed_demo._DEMO_USERS, start=1)
        ]

        user_ids, created = seed_demo._seed_users(cursor, {})

        self.assertEqual(created, 0)
        self.assertEqual(len(user_ids), len(seed_demo._DEMO_USERS))
        self.assertTrue(
            all("SELECT user_id, role" in call.args[0] for call in cursor.execute.call_args_list)
        )

    def test_demo_packages_receive_future_dates_and_destination_links(self) -> None:
        cursor = Mock()
        cursor.fetchall.return_value = []
        cursor.lastrowid = 100
        today = date.today()
        destination_ids = {
            destination.name: index
            for index, destination in enumerate(seed_demo._DEMO_DESTINATIONS, start=1)
        }

        packages, created = seed_demo._seed_packages(cursor, destination_ids, today)

        self.assertEqual(created, len(seed_demo._PACKAGE_PLANS))
        self.assertTrue(all(item.start_date > today for item in packages.values()))
        self.assertTrue(
            any(
                len(call.args[1]) > 1
                for call in cursor.executemany.call_args_list
            )
        )

    def test_reservation_uses_domain_total_and_decrements_available_slots(self) -> None:
        today = date.today()
        package = seed_demo._PackageRecord(
            package_id=8,
            start_date=today + timedelta(days=30),
            unit_price=Decimal("99.50"),
        )
        cursor = Mock()
        cursor.fetchone.return_value = None
        cursor.rowcount = 1

        with patch.object(
            seed_demo,
            "_DEMO_RESERVATIONS",
            (("cliente01@viajesaventura.local", "Paquete demo", 2),),
        ):
            created = seed_demo._seed_reservations(
                cursor,
                {"cliente01@viajesaventura.local": 7},
                {"Paquete demo": package},
                today,
            )

        self.assertEqual(created, 1)
        self.assertEqual(cursor.execute.call_args_list[1].args[1], (2, 8, 2))
        self.assertEqual(
            cursor.execute.call_args_list[2].args[1],
            (7, 8, 2, Decimal("99.50"), Decimal("199.00"), "confirmed"),
        )

    def test_existing_reservation_is_not_duplicated_or_charged_twice(self) -> None:
        today = date.today()
        cursor = Mock()
        cursor.fetchone.return_value = (12,)

        with patch.object(
            seed_demo,
            "_DEMO_RESERVATIONS",
            (("cliente01@viajesaventura.local", "Paquete demo", 2),),
        ):
            created = seed_demo._seed_reservations(
                cursor,
                {"cliente01@viajesaventura.local": 7},
                {
                    "Paquete demo": seed_demo._PackageRecord(
                        8, today + timedelta(days=30), Decimal("99.50")
                    )
                },
                today,
            )

        self.assertEqual(created, 0)
        self.assertEqual(cursor.execute.call_count, 1)

    def test_database_failure_rolls_back_the_seed_transaction(self) -> None:
        connection = Mock()
        cursor = Mock()
        connection.cursor.return_value = cursor
        cursor.fetchone.side_effect = [(1,), (1,)]
        cursor.fetchall.return_value = []

        def fail_destination_insert(*args: object) -> None:
            if (
                args
                and isinstance(args[0], str)
                and args[0].startswith("INSERT INTO destinations")
            ):
                raise RuntimeError("insert failed")

        cursor.execute.side_effect = fail_destination_insert

        with patch.object(seed_demo, "verify_tables"), patch.object(
            seed_demo, "_missing_demo_users", return_value=[]
        ):
            with self.assertRaisesRegex(RuntimeError, "insert failed"):
                seed_demo.seed_demo(lambda: connection)

        connection.start_transaction.assert_called_once_with()
        connection.rollback.assert_called_once_with()
        connection.commit.assert_not_called()
        self.assertTrue(
            any(
                "RELEASE_LOCK" in call.args[0]
                for call in cursor.execute.call_args_list
            )
        )


if __name__ == "__main__":
    unittest.main()
