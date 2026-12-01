import sqlite3
from src.business.models.user import User


class UserRepository:
    def __init__(self, connection):
        self.conn = connection

    def save(self, user: User) -> bool:
        """Registra un nuevo usuario en la base de datos."""
        query = """
        INSERT INTO users (username, password_hash, full_name, role)
        VALUES (?, ?, ?, ?);
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                query,
                (user.username, user.password_hash, user.full_name, user.role),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            # El nombre de usuario ya existe
            return False

    def find_by_username(self, username: str) -> User:
        """Busca un usuario por su nombre de usuario."""
        query = (
            "SELECT id, username, password_hash, full_name, role "
            "FROM users WHERE username = ?;"
        )
        cursor = self.conn.cursor()
        cursor.execute(query, (username,))
        row = cursor.fetchone()
        if row:
            return User(
                user_id=row[0],
                username=row[1],
                password_hash=row[2],
                full_name=row[3],
                role=row[4],
            )
        return None