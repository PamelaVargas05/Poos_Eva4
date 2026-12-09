"""Carga transaccional e idempotente de datos de demostración."""

from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from getpass import getpass
from typing import Callable

import mysql.connector
from mysql.connector.connection import MySQLConnection
from mysql.connector.cursor import MySQLCursor

from src.persistence.viajes_connection import get_connection
from src.viajes.domain import Destination, Reservation, TravelPackage, User
from src.viajes.persistence.schema import verify_tables
from src.viajes.passwords import hash_password

_SEED_LOCK_NAME = "viajes_aventura_demo_seed"

_DEMO_DESTINATIONS = (
    Destination(
        "San Pedro de Atacama",
        "Chile",
        "Desierto de altura, salares, géiseres y cielos despejados.",
    ),
    Destination(
        "Torres del Paine",
        "Chile",
        "Parque nacional patagónico de montañas, lagos y glaciares.",
    ),
    Destination(
        "Valle del Elqui",
        "Chile",
        "Valles cordilleranos, rutas de trekking y observación astronómica.",
    ),
    Destination(
        "Pucón",
        "Chile",
        "Aventura entre volcanes, lagos, ríos y bosques del sur.",
    ),
    Destination(
        "Cajón del Maipo",
        "Chile",
        "Paisajes cordilleranos, senderos de montaña y ríos.",
    ),
    Destination(
        "Rapa Nui",
        "Chile",
        "Patrimonio cultural, volcanes y senderos costeros insulares.",
    ),
)

_DEMO_USERS = (
    ("Administración Demo", "admin.demo@viajesaventura.local", "admin"),
    ("Camila Rojas", "cliente01@viajesaventura.local", "customer"),
    ("Matías Fuentes", "cliente02@viajesaventura.local", "customer"),
    ("Sofía González", "cliente03@viajesaventura.local", "customer"),
    ("Diego Araya", "cliente04@viajesaventura.local", "customer"),
    ("Valentina Soto", "cliente05@viajesaventura.local", "customer"),
)


@dataclass(frozen=True)
class _PackagePlan:
    name: str
    description: str
    days_from_today: int
    duration_days: int
    unit_price: Decimal
    capacity: int
    destination_names: tuple[str, ...]


_PACKAGE_PLANS = (
    _PackagePlan(
        "Trekking en Torres del Paine",
        "Circuito guiado por senderos patagónicos, miradores y lagos.",
        30,
        5,
        Decimal("589000.00"),
        12,
        ("Torres del Paine",),
    ),
    _PackagePlan(
        "Aventura en el desierto de Atacama",
        "Excursiones por el desierto, salares y géiseres de altura.",
        45,
        4,
        Decimal("329000.00"),
        10,
        ("San Pedro de Atacama",),
    ),
    _PackagePlan(
        "Expedición al Valle del Elqui",
        "Trekking cordillerano y observación astronómica guiada.",
        60,
        3,
        Decimal("219000.00"),
        10,
        ("Valle del Elqui",),
    ),
    _PackagePlan(
        "Rafting y naturaleza en Pucón",
        "Rafting guiado y caminatas por el entorno lacustre y volcánico.",
        75,
        3,
        Decimal("179000.00"),
        14,
        ("Pucón",),
    ),
    _PackagePlan(
        "Excursión de montaña en Cajón del Maipo",
        "Caminatas de montaña con guía y contemplación de paisajes andinos.",
        90,
        2,
        Decimal("139000.00"),
        12,
        ("Cajón del Maipo",),
    ),
    _PackagePlan(
        "Exploración cultural y volcánica en Rapa Nui",
        "Recorrido guiado por senderos volcánicos y sitios patrimoniales.",
        105,
        5,
        Decimal("749000.00"),
        10,
        ("Rapa Nui",),
    ),
    _PackagePlan(
        "Travesía astronómica: Atacama y Valle del Elqui",
        "Ruta de varios días entre paisajes desérticos y cielos cordilleranos.",
        120,
        7,
        Decimal("629000.00"),
        8,
        ("San Pedro de Atacama", "Valle del Elqui"),
    ),
)

_DEMO_RESERVATIONS = (
    ("cliente01@viajesaventura.local", "Trekking en Torres del Paine", 2),
    ("cliente02@viajesaventura.local", "Aventura en el desierto de Atacama", 3),
    ("cliente03@viajesaventura.local", "Expedición al Valle del Elqui", 1),
    ("cliente04@viajesaventura.local", "Rafting y naturaleza en Pucón", 2),
    ("cliente05@viajesaventura.local", "Excursión de montaña en Cajón del Maipo", 1),
    (
        "cliente01@viajesaventura.local",
        "Exploración cultural y volcánica en Rapa Nui",
        2,
    ),
    (
        "cliente02@viajesaventura.local",
        "Travesía astronómica: Atacama y Valle del Elqui",
        2,
    ),
)


@dataclass(frozen=True)
class SeedSummary:
    destinations_created: int
    users_created: int
    packages_created: int
    reservations_created: int


@dataclass(frozen=True)
class _PackageRecord:
    package_id: int
    start_date: date
    unit_price: Decimal


def _read_confirmed_password(
    label: str, password_reader: Callable[[str], str]
) -> str:
    password = password_reader(f"Contraseña para {label} (mínimo 10 caracteres): ")
    confirmation = password_reader("Confirme la contraseña: ")
    if password != confirmation:
        raise ValueError("Las contraseñas no coinciden.")
    return password


def _missing_demo_users(
    connection_factory: Callable[[], MySQLConnection],
) -> list[tuple[str, str, str]]:
    emails = tuple(email for _, email, _ in _DEMO_USERS)
    placeholders = ", ".join(["%s"] * len(emails))
    with closing(connection_factory()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                f"SELECT email, role FROM users WHERE email IN ({placeholders})",
                emails,
            )
            existing = {
                str(email).lower(): str(role) for email, role in cursor.fetchall()
            }

    missing: list[tuple[str, str, str]] = []
    for full_name, email, role in _DEMO_USERS:
        existing_role = existing.get(email)
        if existing_role is not None and existing_role != role:
            raise RuntimeError(
                f"La cuenta de demostración {email} ya existe con otro rol."
            )
        if existing_role is None:
            missing.append((full_name, email, role))
    return missing


def _password_hashes_for_missing_users(
    missing_users: list[tuple[str, str, str]],
    password_reader: Callable[[str], str],
) -> dict[str, str]:
    hashes: dict[str, str] = {}
    missing_admin = any(role == "admin" for _, _, role in missing_users)
    missing_customers = [
        email for _, email, role in missing_users if role == "customer"
    ]

    admin_password = (
        _read_confirmed_password("la cuenta administradora demo", password_reader)
        if missing_admin
        else None
    )
    customer_password = (
        _read_confirmed_password("las cuentas cliente demo", password_reader)
        if missing_customers
        else None
    )

    for _, email, role in missing_users:
        password = admin_password if role == "admin" else customer_password
        if password is None:
            raise RuntimeError("No se pudo preparar la contraseña de demostración.")
        hashes[email] = hash_password(password)
    return hashes


def _seed_destinations(cursor: MySQLCursor) -> tuple[dict[str, int], int]:
    destination_ids: dict[str, int] = {}
    created = 0
    for destination in _DEMO_DESTINATIONS:
        cursor.execute(
            "SELECT destination_id FROM destinations "
            "WHERE name = %s AND country = %s FOR UPDATE",
            (destination.name, destination.country),
        )
        rows = cursor.fetchall()
        if len(rows) > 1:
            raise RuntimeError(
                f"Hay destinos duplicados: {destination.name}, {destination.country}."
            )
        if rows:
            destination_id = int(rows[0][0])
        else:
            cursor.execute(
                "INSERT INTO destinations (name, country, description) "
                "VALUES (%s, %s, %s)",
                (destination.name, destination.country, destination.description),
            )
            destination_id = int(cursor.lastrowid)
            created += 1
        destination_ids[destination.name] = destination_id
    return destination_ids, created


def _seed_users(
    cursor: MySQLCursor, password_hashes: dict[str, str]
) -> tuple[dict[str, int], int]:
    user_ids: dict[str, int] = {}
    created = 0
    for full_name, email, role in _DEMO_USERS:
        cursor.execute(
            "SELECT user_id, role FROM users WHERE email = %s FOR UPDATE",
            (email,),
        )
        rows = cursor.fetchall()
        if len(rows) > 1:
            raise RuntimeError(f"Hay cuentas duplicadas para {email}.")
        if rows:
            user_id, existing_role = rows[0]
            if str(existing_role) != role:
                raise RuntimeError(
                    f"La cuenta de demostración {email} ya existe con otro rol."
                )
            user_ids[email] = int(user_id)
            continue

        password_hash = password_hashes.get(email)
        if password_hash is None:
            raise RuntimeError(
                f"No se preparó una contraseña para la cuenta demo {email}."
            )
        user = User(full_name, email, role=role)
        cursor.execute(
            "INSERT INTO users (full_name, email, password_hash, role) "
            "VALUES (%s, %s, %s, %s)",
            (user.full_name, user.email, password_hash, user.role),
        )
        user_ids[email] = int(cursor.lastrowid)
        created += 1
    return user_ids, created


def _seed_packages(
    cursor: MySQLCursor,
    destination_ids: dict[str, int],
    today: date,
) -> tuple[dict[str, _PackageRecord], int]:
    packages: dict[str, _PackageRecord] = {}
    created = 0
    for plan in _PACKAGE_PLANS:
        cursor.execute(
            "SELECT package_id, start_date, unit_price FROM travel_packages "
            "WHERE name = %s FOR UPDATE",
            (plan.name,),
        )
        rows = cursor.fetchall()
        if len(rows) > 1:
            raise RuntimeError(f"Hay paquetes demo duplicados para {plan.name}.")
        if rows:
            package_id, start_date, unit_price = rows[0]
            if not isinstance(start_date, date) or isinstance(start_date, datetime):
                raise RuntimeError(
                    f"La fecha de inicio del paquete {plan.name} no es válida."
                )
            cursor.execute(
                "SELECT destination_id FROM package_destinations "
                "WHERE package_id = %s ORDER BY destination_id",
                (package_id,),
            )
            existing_destinations = {
                int(row[0]) for row in cursor.fetchall()
            }
            expected_destinations = {
                destination_ids[name] for name in plan.destination_names
            }
            if existing_destinations != expected_destinations:
                raise RuntimeError(
                    f"El paquete {plan.name} ya existe con otros destinos; "
                    "no se modificó."
                )
            packages[plan.name] = _PackageRecord(
                int(package_id),
                start_date,
                Decimal(str(unit_price)),
            )
            continue

        start_date = today + timedelta(days=plan.days_from_today)
        end_date = start_date + timedelta(days=plan.duration_days - 1)
        package = TravelPackage(
            plan.name,
            plan.description,
            start_date,
            end_date,
            plan.unit_price,
            plan.capacity,
            [destination_ids[name] for name in plan.destination_names],
        )
        cursor.execute(
            "INSERT INTO travel_packages "
            "(name, description, start_date, end_date, unit_price, available_slots) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (
                package.name,
                package.description,
                package.start_date,
                package.end_date,
                package.unit_price,
                package.available_slots,
            ),
        )
        package_id = int(cursor.lastrowid)
        cursor.executemany(
            "INSERT INTO package_destinations (package_id, destination_id) "
            "VALUES (%s, %s)",
            [(package_id, destination_id) for destination_id in package.destination_ids],
        )
        packages[plan.name] = _PackageRecord(
            package_id,
            package.start_date,
            package.unit_price,
        )
        created += 1
    return packages, created


def _seed_reservations(
    cursor: MySQLCursor,
    user_ids: dict[str, int],
    packages: dict[str, _PackageRecord],
    today: date,
) -> int:
    created = 0
    for email, package_name, travelers in _DEMO_RESERVATIONS:
        package = packages[package_name]
        if package.start_date <= today:
            continue
        user_id = user_ids[email]
        cursor.execute(
            "SELECT reservation_id FROM reservations "
            "WHERE user_id = %s AND package_id = %s "
            "ORDER BY reservation_id LIMIT 1 FOR UPDATE",
            (user_id, package.package_id),
        )
        if cursor.fetchone() is not None:
            continue

        reservation = Reservation(
            user_id,
            package.package_id,
            travelers,
            package.unit_price,
        )
        cursor.execute(
            "UPDATE travel_packages SET available_slots = available_slots - %s "
            "WHERE package_id = %s AND available_slots >= %s",
            (travelers, package.package_id, travelers),
        )
        if cursor.rowcount != 1:
            raise RuntimeError(
                f"No hay cupos suficientes para la reserva demo de {package_name}."
            )
        cursor.execute(
            "INSERT INTO reservations "
            "(user_id, package_id, travelers, unit_price, total_price, status) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (
                reservation.user_id,
                reservation.package_id,
                reservation.travelers,
                reservation.unit_price,
                reservation.total_price,
                reservation.status,
            ),
        )
        created += 1
    return created


def seed_demo(
    connection_factory: Callable[[], MySQLConnection] = get_connection,
    password_reader: Callable[[str], str] = getpass,
) -> SeedSummary:
    """Inserta registros faltantes sin modificar ni borrar datos existentes."""
    verify_tables(connection_factory)
    missing_users = _missing_demo_users(connection_factory)
    password_hashes = _password_hashes_for_missing_users(
        missing_users, password_reader
    )
    today = date.today()

    with closing(connection_factory()) as connection:
        with closing(connection.cursor()) as cursor:
            lock_acquired = False
            try:
                cursor.execute("SELECT GET_LOCK(%s, %s)", (_SEED_LOCK_NAME, 10))
                lock = cursor.fetchone()
                if lock is None or lock[0] != 1:
                    raise RuntimeError(
                        "No se pudo obtener el bloqueo para cargar los datos demo."
                    )
                lock_acquired = True
                connection.start_transaction()

                destination_ids, destinations_created = _seed_destinations(cursor)
                user_ids, users_created = _seed_users(cursor, password_hashes)
                packages, packages_created = _seed_packages(
                    cursor, destination_ids, today
                )
                reservations_created = _seed_reservations(
                    cursor, user_ids, packages, today
                )
                connection.commit()
            except Exception:
                connection.rollback()
                raise
            finally:
                if lock_acquired:
                    cursor.execute("SELECT RELEASE_LOCK(%s)", (_SEED_LOCK_NAME,))
                    cursor.fetchone()

    return SeedSummary(
        destinations_created=destinations_created,
        users_created=users_created,
        packages_created=packages_created,
        reservations_created=reservations_created,
    )


def main() -> int:
    try:
        summary = seed_demo()
    except (ConnectionError, RuntimeError, ValueError, mysql.connector.Error) as error:
        print(f"No se pudieron cargar los datos de demostración: {error}")
        return 1

    print("Carga de demostración completada.")
    print(
        f"Registros nuevos: {summary.destinations_created} destinos, "
        f"{summary.packages_created} paquetes, {summary.users_created} usuarios "
        f"y {summary.reservations_created} reservas."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
