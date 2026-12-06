
import sqlite3
from pathlib import Path


class Database:
    """Handles connections to the university SQLite database."""

    def __init__(self):
        # Locate university.db inside the database folder
        self.db_path = Path(__file__).resolve().parent / "university.db"

        if not self.db_path.exists():
            raise FileNotFoundError(
                f"Database file not found: {self.db_path}"
            )

    def connect(self):
        """Open a connection to SQLite."""
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def get_tables(self):
        """Return all table names."""
        with self.connect() as connection:
            cursor = connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                ORDER BY name
                """
            )
            return [row["name"] for row in cursor.fetchall()]
